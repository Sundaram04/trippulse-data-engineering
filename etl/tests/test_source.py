from datetime import date

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from etl.extraction import (
    DataContractError,
    copy_verified,
    file_sha256,
    inspect_source,
    load_zones,
    sample_month,
)


def test_sample_is_exact_reproducible_and_covers_each_day(tmp_path):
    source = tmp_path / 'trips.parquet'
    pickup = pa.array([f'2024-01-{day:02}T08:00:00' for day in range(1, 5) for _ in range(10)])
    pq.write_table(pa.table({'tpep_pickup_datetime': pickup, 'payload': range(40)}), source, row_group_size=7)
    first = tmp_path / 'first.parquet'
    second = tmp_path / 'second.parquet'

    sha = sample_month(source, first, date(2024, 1, 1), 12, ('tpep_pickup_datetime', 'payload'))
    assert sha == sample_month(source, second, date(2024, 1, 1), 12, ('tpep_pickup_datetime', 'payload'))
    sample = pq.read_table(first).to_pylist()
    assert sample == pq.read_table(second).to_pylist()
    assert len({row['source_row'] for row in sample}) == 12
    assert [sum(row['payload'] // 10 == index for row in sample) for index in range(4)] == [3] * 4
    with pytest.raises(DataContractError, match='40'):
        sample_month(source, second, date(2024, 1, 1), 41, ('tpep_pickup_datetime', 'payload'))


def test_integrity_copy_rejects_incorrect_digest_without_replacing_destination(tmp_path):
    source = tmp_path / 'source'
    destination = tmp_path / 'dest'
    source.write_bytes(b'new payload')
    destination.write_bytes(b'known payload')
    with pytest.raises(DataContractError, match='checksum'):
        copy_verified(str(source), destination, expected_sha256='a' * 64)
    assert destination.read_bytes() == b'known payload'
    copy_verified(str(source), destination, expected_sha256=file_sha256(source))
    assert destination.read_bytes() == b'new payload'


def test_schema_validation_checks_missing_and_incompatible_columns(tmp_path):
    path = tmp_path / 'invalid.parquet'
    pq.write_table(pa.table({'VendorID': ['not the documented physical type']}), path)
    with pytest.raises(DataContractError, match='missing .*tpep_pickup_datetime'):
        inspect_source(path)
    with pytest.raises(DataContractError, match='type .*VendorID'):
        inspect_source(path, {'VendorID': 'number'})


def test_zone_lookup_rejects_duplicate_identifiers(tmp_path):
    zones = tmp_path / 'zones.csv'
    zones.write_text('LocationID,Borough,Zone,service_zone\n1,Queens,Newark,EWR\n1,Queens,JFK,Airports\n')
    with pytest.raises(DataContractError, match='LocationID'):
        load_zones(zones)
