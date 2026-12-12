"""Business validation and row accounting for transformed records."""

from collections import Counter

import pyarrow.parquet as pq

from .extraction import DataContractError

VENDOR_IDS = (1, 2, 6, 7)
PAYMENT_IDS = tuple(range(7))
UNKNOWN_ZONE_IDS = (264, 265)


def reconcile_counts(input_count, accepted, rejected, duplicate):
    if min(input_count, accepted, rejected, duplicate) < 0 or input_count != accepted + rejected + duplicate:
        raise DataContractError(f'count reconciliation failed: {input_count} != {accepted} + {rejected} + {duplicate}')


def quality_metrics(path, expected_input):
    metrics = Counter({'input_rows': 0, 'candidate_rows': 0, 'rejected_rows': 0,
                       'accepted_refund_candidates': 0, 'missing_optional_passenger_candidates': 0,
                       'unknown_zone_candidates': 0})
    projection = ['reject_reason', 'fare_amount', 'total_amount', 'passenger_count', 'pickup_zone_id', 'dropoff_zone_id']
    for rows in pq.ParquetFile(path).iter_batches(columns=projection):
        for row in rows.to_pylist():
            metrics['input_rows'] += 1
            if reason := row['reject_reason']:
                metrics['rejected_rows'] += 1
                metrics[f'rejected.{reason}'] += 1
                continue
            metrics['candidate_rows'] += 1
            if row['fare_amount'] < 0 or row['total_amount'] < 0:
                metrics['accepted_refund_candidates'] += 1
            if row['passenger_count'] is None:
                metrics['missing_optional_passenger_candidates'] += 1
            if row['pickup_zone_id'] in UNKNOWN_ZONE_IDS or row['dropoff_zone_id'] in UNKNOWN_ZONE_IDS:
                metrics['unknown_zone_candidates'] += 1
    reconcile_counts(expected_input, metrics['candidate_rows'], metrics['rejected_rows'], 0)
    return dict(metrics)
