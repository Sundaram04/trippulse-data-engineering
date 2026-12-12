"""Download, inspect and reproducibly sample TLC Parquet files."""

import hashlib
import json
import os
import tempfile
from calendar import monthrange
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

TLC_HOST = 'https://d37ci6vzurychx.cloudfront.net'
ZONE_URL = f'{TLC_HOST}/misc/taxi_zone_lookup.csv'
SEED = 202401
SAMPLING_METHOD = 'v1: pickup-day proportional strata with out-of-month/null stratum; largest remainder allocation; PCG64 seed 202401; original row indices'
TYPES = {
    'VendorID': 'number', 'tpep_pickup_datetime': 'timestamp', 'tpep_dropoff_datetime': 'timestamp',
    'passenger_count': 'number', 'trip_distance': 'number', 'PULocationID': 'number',
    'DOLocationID': 'number', 'payment_type': 'number', 'fare_amount': 'number', 'total_amount': 'number',
}
EXTRAS = (
    'RatecodeID', 'store_and_fwd_flag', 'extra', 'mta_tax', 'tip_amount', 'tolls_amount',
    'improvement_surcharge', 'congestion_surcharge', 'Airport_fee',
)


class DataContractError(ValueError):
    """An input or persisted artifact violates its documented contract."""


def source_filename(month):
    return f'yellow_tripdata_{month:%Y-%m}.parquet'


def file_sha256(path):
    with Path(path).open('rb') as source:
        return hashlib.file_digest(source, 'sha256').hexdigest()


def atomic_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix='.part', delete=False, mode='w', encoding='utf-8') as stream:
        temporary = Path(stream.name)
        try:
            json.dump(value, stream, indent=2, default=str, allow_nan=False)
            stream.write('\n')
        except BaseException:
            stream.close()
            temporary.unlink(missing_ok=True)
            raise
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def check_available(locator):
    if not locator.startswith('https://'):
        if Path(locator).stat().st_size <= 0:
            raise DataContractError(f'empty source {locator}')
        return
    request = Request(locator, method='HEAD', headers={'User-Agent': 'TripPulse/1.0'})
    with urlopen(request, timeout=30) as response:
        if response.headers.get('Content-Length') == '0':
            raise DataContractError(f'empty source {locator}')


def copy_verified(locator, destination, expected_sha256=None):
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256()
    remote = locator.startswith('https://')
    source = urlopen(Request(locator, headers={'User-Agent': 'TripPulse/1.0'}), timeout=120) if remote else Path(locator).open('rb')
    temporary = None
    try:
        with source, tempfile.NamedTemporaryFile(dir=destination.parent, suffix='.part', delete=False) as output:
            temporary = Path(output.name)
            size = 0
            while chunk := source.read(1024 * 1024):
                output.write(chunk)
                digest.update(chunk)
                size += len(chunk)
            expected = source.headers.get('Content-Length') if remote else str(Path(locator).stat().st_size)
        actual = digest.hexdigest()
        if not size or (expected is not None and int(expected) != size):
            raise DataContractError(f'incomplete source transfer for {locator}: {size} bytes')
        if expected_sha256 and expected_sha256 != actual:
            raise DataContractError(f'source checksum mismatch for {locator}')
        os.replace(temporary, destination)
        return actual
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def inspect_source(path, types=None):
    """Reject missing columns and incompatible physical types before sampling."""
    source = pq.ParquetFile(path)
    required = TYPES if types is None else types
    fields = {field.name: field.type for field in source.schema_arrow}
    missing = set(required) - fields.keys()
    if missing:
        raise DataContractError(f'missing required columns: {", ".join(sorted(missing))}')
    for name, constraint in required.items():
        arrow_type = fields[name]
        number = pa.types.is_integer(arrow_type) or pa.types.is_floating(arrow_type) or pa.types.is_decimal(arrow_type)
        timestamp = pa.types.is_timestamp(arrow_type) and arrow_type.tz is None
        if not (number if constraint == 'number' else timestamp):
            raise DataContractError(f'incompatible physical type for {name}: {arrow_type}; expected {constraint}')
    return {
        'source_row_count': source.metadata.num_rows,
        'columns': list(fields),
        'physical_schema': {key: str(value) for key, value in fields.items()},
        'additional_columns': sorted(set(fields) - set(required) - set(EXTRAS)),
    }


def load_zones(path):
    zones = pd.read_csv(path, dtype={'LocationID': 'Int64', 'Borough': 'string', 'Zone': 'string', 'service_zone': 'string'})
    required = ('LocationID', 'Borough', 'Zone', 'service_zone')
    if not set(required).issubset(zones.columns):
        raise DataContractError('zone lookup is missing one or more required columns')
    if zones.empty or zones.LocationID.isna().any() or zones.LocationID.duplicated().any() or not zones.LocationID.between(1, 32767).all():
        raise DataContractError('zone lookup requires distinct positive LocationID values')
    unknown = zones.LocationID.isin([264, 265])
    zones.loc[unknown, ['Borough', 'Zone']] = zones.loc[unknown, ['Borough', 'Zone']].fillna('Unknown')
    if zones[['Borough', 'Zone']].isna().any().any():
        raise DataContractError('zone lookup requires names and boroughs')
    zones = zones.fillna({'service_zone': 'Unknown'}).sort_values('LocationID')
    return [(int(zone_id), name, borough, service) for zone_id, borough, name, service in zones[list(required)].itertuples(index=False, name=None)]


def _selected_rows(source, month, sample_size):
    total = source.metadata.num_rows
    if not 0 < sample_size <= total:
        raise DataContractError(f'sample size must be between 1 and the {total} original rows')
    if sample_size == total:
        return np.arange(total)
    days = monthrange(month.year, month.month)[1]
    strata = np.empty(total, dtype=np.int8)
    cursor = 0
    for batch in source.iter_batches(columns=['tpep_pickup_datetime']):
        pickups = pd.to_datetime(batch.column(0).to_pandas(), errors='coerce')
        in_month = (pickups.dt.year == month.year) & (pickups.dt.month == month.month)
        strata[cursor:cursor + len(batch)] = pickups.dt.day.where(in_month, 0).astype('int8')
        cursor += len(batch)

    counts = np.bincount(strata, minlength=days + 1)
    allocation, remainders = np.divmod(counts * sample_size, total)
    remaining = sample_size - int(allocation.sum())
    order = sorted(range(len(remainders)), key=lambda day: (-remainders[day], day))
    allocation[order[:remaining]] += 1
    rng = np.random.Generator(np.random.PCG64(SEED))
    return np.sort(np.concatenate([
        rng.choice(np.flatnonzero(strata == day), size=take, replace=False, shuffle=False)
        for day, take in enumerate(allocation) if take
    ]))


def sample_month(path, output, month: date, sample_size, columns):
    source = pq.ParquetFile(path)
    indexes = _selected_rows(source, month, sample_size)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    schema = pa.schema([source.schema_arrow.field(name) for name in columns] + [pa.field('source_row', pa.int64())])
    sample_hash = hashlib.sha256(indexes.astype('<i8', copy=False).tobytes()).hexdigest()
    with tempfile.NamedTemporaryFile(dir=output.parent, suffix='.parquet.part', delete=False) as stream:
        temporary = Path(stream.name)
    try:
        with pq.ParquetWriter(temporary, schema, compression='snappy') as writer:
            start = 0
            for batch in source.iter_batches(columns=list(columns)):
                end = start + len(batch)
                left, right = np.searchsorted(indexes, [start, end])
                if left != right:
                    selected = indexes[left:right]
                    subset = batch.take(pa.array(selected - start))
                    writer.write_batch(pa.RecordBatch.from_arrays([*subset.columns, pa.array(selected)], schema=schema))
                start = end
        os.replace(temporary, output)
        return sample_hash
    finally:
        temporary.unlink(missing_ok=True)
