import json
import os
from datetime import date
from pathlib import Path

import psycopg
import pytest

from etl.__main__ import main
from etl.benchmark import benchmark
from etl.extraction import DataContractError
from etl.fixtures import generate
from etl.loading import migrate, snapshot
from etl.pipeline import STAGES, execute_stage, parse_month, record_failure, run_batch


@pytest.fixture(scope='module')
def pg_dsn():
    dsn = os.getenv('TRIPPULSE_TEST_DSN')
    if not dsn:
        pytest.skip('TRIPPULSE_TEST_DSN requires an empty disposable PostgreSQL database')
    migrate(dsn)
    return dsn


@pytest.fixture(scope='module')
def fixture_dir(tmp_path_factory):
    return generate(tmp_path_factory.mktemp('source-fixtures'))


def test_pipeline_rerun_keeps_counts_fingerprints_and_analytics(pg_dsn, fixture_dir, tmp_path):
    def run(key):
        return run_batch('2024-01', key, 12, fixture_dir=fixture_dir, work_dir=tmp_path, dsn=pg_dsn)

    initial = run('test-initial')
    original = snapshot(pg_dsn)
    rerun = run('test-rerun')
    assert snapshot(pg_dsn) == original
    assert original['fact_count'] == 4
    for batch in (initial, rerun):
        assert (batch['input_count'], batch['accepted_count'], batch['rejected_count'], batch['duplicate_count']) == (12, 4, 7, 1)
        assert batch['status'] == 'SUCCEEDED'
    assert (initial['inserted_count'], rerun['inserted_count']) == (4, 0)
    assert initial['dataset_fingerprint'] == rerun['dataset_fingerprint']
    exported = next((tmp_path / 'runs/2024-01').glob('*/dashboard-data.json'))
    cube = json.loads(exported.read_text(encoding='utf-8'))['cube']
    assert sum(row[6] for row in cube) == pytest.approx(28.9)
    assert sum(row[7] for row in cube) == 7920

    with psycopg.connect(pg_dsn) as connection:
        assert connection.execute('SELECT sum(trip_count) FROM analytics.hourly_zone_demand').fetchone()[0] == 4
        result = connection.execute('SELECT pickup_hour, count(*) FROM warehouse.fact_trips GROUP BY 1 ORDER BY 1').fetchall()
        assert result == [(8, 2), (18, 2)]
        refund = connection.execute('SELECT fare_amount, total_amount FROM warehouse.fact_trips WHERE fare_amount < 0').fetchone()
        assert tuple(refund) == (-12, -15)
        reason_count = connection.execute('''SELECT count(DISTINCT rejected.reason), count(*)
            FROM audit.etl_rejected_records rejected JOIN audit.etl_batch_runs r ON r.id = rejected.run_id
            WHERE r.run_key = %s''', ('test-rerun',)).fetchone()
        assert reason_count == (7, 7)

        demand_queries = Path('database/queries/demand.sql').read_text(encoding='utf-8').split(';')
        demand_results = [connection.execute(query).fetchall() for query in demand_queries if query.strip()]
        assert demand_results[0] == [(4,)]
        assert demand_results[1] == [(date(2024, 1, 1), 4)]
        assert demand_results[3][8] == (8, 2)
        assert len(demand_results[3]) == 24
        with pytest.raises(psycopg.errors.UniqueViolation), connection.transaction():
            connection.execute('''INSERT INTO warehouse.fact_trips (fingerprint, batch_month, pickup_at, dropoff_at,
                pickup_date, pickup_hour, pickup_zone_id, dropoff_zone_id, passenger_count, distance_miles, fare_amount,
                total_amount, duration_seconds, payment_type_id, vendor_id)
                SELECT fingerprint, batch_month, pickup_at, dropoff_at, pickup_date, pickup_hour, pickup_zone_id, dropoff_zone_id,
                passenger_count, distance_miles, fare_amount, total_amount, duration_seconds, payment_type_id, vendor_id
                FROM warehouse.fact_trips LIMIT 1''')
        with pytest.raises(psycopg.errors.CheckViolation), connection.transaction():
            connection.execute('UPDATE warehouse.fact_trips SET duration_seconds = 0')

    result = benchmark(pg_dsn, samples=2)
    assert result['equivalent_results'] is True
    assert len(result['with_index']) == len(result['without_index']) == 2
    with psycopg.connect(pg_dsn) as connection:
        assert connection.execute("SELECT to_regclass('warehouse.fact_trips_month_zone_at_idx')").fetchone()[0] is not None


def test_failure_audit_records_execution_without_a_fact_commit(pg_dsn):
    original = snapshot(pg_dsn)
    record_failure('2024-02', 'test-failure', 'source unavailable', dsn=pg_dsn)
    assert snapshot(pg_dsn) == original
    with psycopg.connect(pg_dsn) as connection:
        row = connection.execute('SELECT status, error_message FROM audit.etl_batch_runs WHERE run_key = %s', ('test-failure',)).fetchone()
        assert row == ('FAILED', 'source unavailable')


def test_transaction_rolls_back_on_fact_constraint_failure(pg_dsn, fixture_dir, tmp_path):
    for stage in STAGES[:10]:
        execute_stage(stage, '2024-03', 'test-rollback', 12, fixture_dir=fixture_dir, work_dir=tmp_path, dsn=pg_dsn)
    original = snapshot(pg_dsn)
    with psycopg.connect(pg_dsn) as connection:
        connection.execute("UPDATE staging.staging_trips SET vendor_id = 30000 WHERE run_key = 'test-rollback' AND dedup_rank = 1")
    with pytest.raises(psycopg.errors.ForeignKeyViolation):
        execute_stage('load_fact_tables', '2024-03', 'test-rollback', 12, fixture_dir=fixture_dir, work_dir=tmp_path, dsn=pg_dsn)
    assert snapshot(pg_dsn) == original
    with psycopg.connect(pg_dsn) as connection:
        assert connection.execute("SELECT status FROM audit.etl_batch_runs WHERE run_key = 'test-rollback'").fetchone()[0] == 'RUNNING'
        assert connection.execute("SELECT count(*) FROM audit.etl_rejected_records r JOIN audit.etl_batch_runs b ON b.id = r.run_id WHERE b.run_key = 'test-rollback'").fetchone()[0] == 0


def test_cli_generates_fixtures_and_rejects_no_command(tmp_path, capsys):
    assert main(['fixtures', '--output', str(tmp_path)]) == 0
    assert (tmp_path / 'yellow_tripdata_2024-06.parquet').is_file()
    assert Path(capsys.readouterr().out.strip()).resolve() == tmp_path.resolve()
    with pytest.raises(SystemExit) as error:
        main([])
    assert error.value.code == 2


@pytest.mark.parametrize('value', ['2024-00', '2024-1', '2024-01-02', date(2024, 1, 2)])
def test_rejects_invalid_batch_month(value):
    with pytest.raises(DataContractError, match='first day'):
        parse_month(value)
