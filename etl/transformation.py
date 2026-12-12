"""Apply typed Spark expressions to the deterministic monthly sample."""

import os
import tempfile
from datetime import timedelta
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from .extraction import EXTRAS, TYPES, DataContractError
from .validation import PAYMENT_IDS, VENDOR_IDS, reconcile_counts

OUTPUT_SCHEMA = pa.schema([
    ('source_row', pa.int64()), ('reject_reason', pa.string()), ('record', pa.string()),
    ('fingerprint', pa.string()), ('pickup_at', pa.timestamp('us')), ('dropoff_at', pa.timestamp('us')),
    ('pickup_zone_id', pa.int16()), ('dropoff_zone_id', pa.int16()), ('passenger_count', pa.int16()),
    ('distance_miles', pa.decimal128(10, 3)), ('fare_amount', pa.decimal128(12, 2)),
    ('total_amount', pa.decimal128(12, 2)), ('duration_seconds', pa.int32()),
    ('payment_type_id', pa.int16()), ('vendor_id', pa.int16()),
])


def _spark():
    from pyspark.sql import SparkSession

    if os.name == 'nt':
        os.environ.setdefault('SPARK_LOCAL_IP', '127.0.0.1')
    return (SparkSession.builder.appName('TripPulse monthly TLC transformation')
            .master(os.getenv('TRIPPULSE_SPARK_MASTER', 'local[2]'))
            .config('spark.driver.memory', os.getenv('TRIPPULSE_SPARK_DRIVER_MEMORY', '1g'))
            .config('spark.sql.session.timeZone', 'UTC')
            .config('spark.sql.shuffle.partitions', '4')
            .config('spark.sql.parquet.datetimeRebaseModeInRead', 'CORRECTED')
            .config('spark.ui.enabled', 'false').getOrCreate())


def _typed_trips(frame, month, zone_ids):
    from pyspark.sql import functions as F

    raw = set(frame.columns)
    payload = F.to_json(F.struct(*[
        (F.col(field) if field in raw else F.lit(None)).cast('string').alias(field)
        for field in (*TYPES, *EXTRAS)
    ]), {'ignoreNullFields': 'false'})
    pickup = F.col('tpep_pickup_datetime').cast('timestamp_ntz')
    dropoff = F.col('tpep_dropoff_datetime').cast('timestamp_ntz')
    duration = ((F.unix_micros(dropoff.cast('timestamp')) - F.unix_micros(pickup.cast('timestamp'))) / 1_000_000).cast('int')
    end = (month.replace(day=28) + timedelta(days=4)).replace(day=1)

    def number(field):
        return F.col(field).cast('double')

    def valid_id(field, allowed):
        return number(field).isin(list(allowed))

    distance, fare, total = map(number, ('trip_distance', 'fare_amount', 'total_amount'))
    passenger = number('passenger_count')
    mandatory = [name for name in TYPES if name != 'passenger_count']
    missing = F.coalesce(*[F.when(F.col(field).isNull(), F.lit(True)) for field in mandatory], F.lit(False))
    reason = (
        F.when(missing, 'missing_mandatory')
        .when(pickup.isNull() | dropoff.isNull(), 'invalid_timestamp')
        .when((pickup < F.lit(month)) | (pickup >= F.lit(end)), 'pickup_outside_batch_month')
        .when(dropoff <= pickup, 'nonpositive_duration')
        .when(~duration.between(1, 86400) | duration.isNull(), 'invalid_duration')
        .when(passenger.isNotNull() & (~passenger.between(0, 9) | (F.floor(passenger) != passenger)), 'invalid_passenger_count')
        .when(~distance.between(0, 500) | distance.isNull(), 'invalid_distance')
        .when(~fare.between(-10000, 10000) | ~total.between(-10000, 10000) | fare.isNull() | total.isNull()
              | (fare * total < 0), 'invalid_monetary_value')
        .when(~valid_id('PULocationID', zone_ids), 'invalid_pickup_zone')
        .when(~valid_id('DOLocationID', zone_ids), 'invalid_dropoff_zone')
        .when(~valid_id('payment_type', PAYMENT_IDS), 'invalid_payment_type')
        .when(~valid_id('VendorID', VENDOR_IDS), 'invalid_vendor')
    )
    frame = frame.withColumn('reject_reason', reason).withColumn('source_payload', payload)
    accepted = F.col('reject_reason').isNull()
    return frame.select(
        'source_row', 'reject_reason', F.when(~accepted, F.col('source_payload')).alias('record'),
        F.when(accepted, F.sha2(F.col('source_payload'), 256)).alias('fingerprint'),
        F.when(accepted, pickup).alias('pickup_at'), F.when(accepted, dropoff).alias('dropoff_at'),
        F.when(accepted, F.col('PULocationID').cast('smallint')).alias('pickup_zone_id'),
        F.when(accepted, F.col('DOLocationID').cast('smallint')).alias('dropoff_zone_id'),
        F.when(accepted, F.col('passenger_count').cast('smallint')).alias('passenger_count'),
        F.when(accepted, F.col('trip_distance').cast('decimal(10,3)')).alias('distance_miles'),
        F.when(accepted, F.col('fare_amount').cast('decimal(12,2)')).alias('fare_amount'),
        F.when(accepted, F.col('total_amount').cast('decimal(12,2)')).alias('total_amount'),
        F.when(accepted, duration).alias('duration_seconds'),
        F.when(accepted, F.col('payment_type').cast('smallint')).alias('payment_type_id'),
        F.when(accepted, F.col('VendorID').cast('smallint')).alias('vendor_id'),
    ).orderBy('source_row')


def transform(sample_path, output, month, zone_ids):
    spark = _spark()
    spark.sparkContext.setLogLevel('WARN')
    output = Path(output)
    with tempfile.NamedTemporaryFile(dir=output.parent, suffix='.parquet.part', delete=False) as stream:
        temporary = Path(stream.name)
    try:
        frame = spark.read.parquet(Path(sample_path).resolve().as_uri())
        typed = _typed_trips(frame, month, zone_ids)
        packet = []
        with pq.ParquetWriter(temporary, OUTPUT_SCHEMA, compression='snappy') as writer:
            for row in typed.toLocalIterator():
                packet.append(row.asDict())
                if len(packet) == 8192:
                    writer.write_table(pa.Table.from_pylist(packet, schema=OUTPUT_SCHEMA))
                    packet.clear()
            if packet:
                writer.write_table(pa.Table.from_pylist(packet, schema=OUTPUT_SCHEMA))
        os.replace(temporary, output)
    finally:
        spark.stop()
        temporary.unlink(missing_ok=True)


def deduplicate(path, output, metrics):
    """Keep first valid source row per fingerprint, retaining ranks for audit accounting."""
    schema = OUTPUT_SCHEMA.append(pa.field('dedup_rank', pa.int32()))
    output = Path(output)
    ranks = {}
    duplicates = 0
    last_row = -1
    with tempfile.NamedTemporaryFile(dir=output.parent, suffix='.parquet.part', delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with pq.ParquetWriter(temporary, schema, compression='snappy') as writer:
            for batch in pq.ParquetFile(path).iter_batches():
                data = batch.to_pylist()
                for row in data:
                    if row['source_row'] <= last_row:
                        raise DataContractError('transformed source row IDs are out of order or repeated')
                    last_row = row['source_row']
                    row['dedup_rank'] = None
                    if fingerprint := row['fingerprint']:
                        rank = ranks.get(fingerprint, 0) + 1
                        ranks[fingerprint] = rank
                        row['dedup_rank'] = rank
                        duplicates += int(rank > 1)
                writer.write_table(pa.Table.from_pylist(data, schema=schema))
        reconcile_counts(metrics['input_rows'], len(ranks), metrics['rejected_rows'], duplicates)
        os.replace(temporary, output)
        return {'unique_candidates': len(ranks), 'within_batch_duplicates': duplicates}
    finally:
        temporary.unlink(missing_ok=True)
