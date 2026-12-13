"""Transactional PostgreSQL staging, dimensional loading and verification."""

import hashlib
import json
import os
from pathlib import Path

import psycopg
import pyarrow.parquet as pq
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

from .extraction import DataContractError, file_sha256
from .transformation import OUTPUT_SCHEMA
from .validation import reconcile_counts

ROOT = Path(__file__).resolve().parents[1]
LOAD_LOCK = 73200021
MIGRATION_LOCK = 73200022
REFRESH_LOCK = 73200023
BATCH_SELECT = 'SELECT * FROM audit.etl_batch_runs WHERE run_key = %s'
STAGING_COLUMNS = ('run_key', *OUTPUT_SCHEMA.names, 'dedup_rank')
FACT_FIELDS = tuple(name for name in OUTPUT_SCHEMA.names if name not in ('source_row', 'record', 'reject_reason'))
CUBE_QUERY = '''SELECT batch_month, pickup_zone_id, iso_weekday, pickup_hour, payment_type_id,
                       trip_count, distance_sum, duration_seconds_sum, fare_sum, total_sum
                FROM analytics.pickup_demand_cube'''


def connect(dsn=None, **kwargs):
    dsn = dsn or os.getenv('TRIPPULSE_DSN')
    if not dsn:
        raise DataContractError('TRIPPULSE_DSN must identify the warehouse PostgreSQL database')
    return psycopg.connect(dsn, connect_timeout=10, **kwargs)


def migrate(dsn=None):
    with connect(dsn) as connection:
        connection.execute('SELECT pg_advisory_xact_lock(%s)', (MIGRATION_LOCK,))
        connection.execute('''CREATE TABLE IF NOT EXISTS public.trippulse_migrations (
            filename text PRIMARY KEY, sha256 text NOT NULL, applied_at timestamptz NOT NULL DEFAULT clock_timestamp()
        )''')
        hashes = dict(connection.execute('SELECT filename, sha256 FROM public.trippulse_migrations').fetchall())
        for migration in sorted((ROOT / 'database/migrations').glob('V*.sql')):
            digest = file_sha256(migration)
            if migration.name in hashes:
                if hashes[migration.name] != digest:
                    raise DataContractError(f'applied migration {migration.name} differs from the original')
                continue
            connection.execute(migration.read_text(encoding='utf-8'))
            connection.execute('INSERT INTO public.trippulse_migrations (filename, sha256) VALUES (%s, %s)', (migration.name, digest))


def _begin(connection, month, run_key):
    connection.execute('''INSERT INTO audit.etl_batch_runs (run_key, batch_month, status)
        VALUES (%s, %s, 'RUNNING') ON CONFLICT (run_key) DO NOTHING''', (run_key, month))
    batch = connection.execute(BATCH_SELECT + ' FOR UPDATE', (run_key,)).fetchone()
    if batch['batch_month'] != month:
        raise DataContractError('run key is already bound to a different batch month')
    return batch


def begin_batch(dsn, month, run_key):
    with connect(dsn, row_factory=dict_row) as connection:
        batch = _begin(connection, month, run_key)
        if batch['status'] == 'FAILED':
            connection.execute('''UPDATE audit.etl_batch_runs SET status = 'RUNNING', finished_at = NULL,
                duration_seconds = NULL, error_message = NULL WHERE id = %s''', (batch['id'],))


def fail_batch(dsn, month, run_key, error):
    with connect(dsn, row_factory=dict_row) as connection:
        batch = _begin(connection, month, run_key)
        if batch['status'] != 'SUCCEEDED':
            connection.execute('''UPDATE audit.etl_batch_runs SET status = 'FAILED', finished_at = statement_timestamp(),
                duration_seconds = extract(epoch FROM statement_timestamp() - started_at), error_message = %s
                WHERE id = %s''', (str(error)[:1000], batch['id']))


def stage_trips(dsn, month, run_key, source):
    with connect(dsn, row_factory=dict_row) as connection:
        batch = _begin(connection, month, run_key)
        if batch['status'] == 'SUCCEEDED':
            return batch['input_count']
        connection.execute('DELETE FROM staging.staging_trips WHERE run_key = %s', (run_key,))
        with connection.cursor().copy(f'COPY staging.staging_trips ({", ".join(STAGING_COLUMNS)}) FROM STDIN') as copy:
            for packet in pq.ParquetFile(source).iter_batches():
                for trip in packet.to_pylist():
                    if trip['record'] is not None:
                        trip['record'] = Jsonb(json.loads(trip['record']))
                    copy.write_row((run_key, *(trip[name] for name in STAGING_COLUMNS[1:])))
        return connection.execute('SELECT count(*) AS total FROM staging.staging_trips WHERE run_key = %s', (run_key,)).fetchone()['total']


def load_dimensions(dsn, run_key, zones):
    with connect(dsn) as connection, connection.cursor() as cursor:
        cursor.executemany('''INSERT INTO warehouse.dim_taxi_zone (id, name, borough, service_zone)
            VALUES (%s, %s, %s, %s) ON CONFLICT (id) DO NOTHING''', zones)
        stored = {row[0]: tuple(row) for row in connection.execute('SELECT id, name, borough, service_zone FROM warehouse.dim_taxi_zone')}
        if any(stored[zone[0]] != zone for zone in zones):
            raise DataContractError('zone lookup conflicts with established warehouse labels')
        connection.execute('''INSERT INTO warehouse.dim_date (day)
            SELECT DISTINCT pickup_at::date FROM staging.staging_trips
            WHERE run_key = %s AND reject_reason IS NULL ON CONFLICT (day) DO NOTHING''', (run_key,))
        return len(zones)


def _bound_source(connection, month, manifest):
    keys = ('dataset_fingerprint', 'source_sha256', 'zone_sha256', 'sample_sha256', 'source_row_count', 'sample_row_count', 'sampling_method')
    connection.execute('''INSERT INTO audit.batch_sources (batch_month, dataset_fingerprint, source_sha256,
        zone_sha256, sample_sha256, source_row_count, sample_row_count, sampling_method)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s) ON CONFLICT (batch_month) DO NOTHING''',
        (month, *(manifest[key] for key in keys)))
    expected = connection.execute('SELECT dataset_fingerprint FROM audit.batch_sources WHERE batch_month = %s', (month,)).fetchone()
    if expected['dataset_fingerprint'] != manifest['dataset_fingerprint']:
        raise DataContractError(f'{month:%Y-%m} already has a different immutable dataset fingerprint')


def load_facts(dsn, month, run_key, manifest, quality):
    with connect(dsn, row_factory=dict_row) as connection:
        connection.execute('SELECT pg_advisory_xact_lock(%s)', (LOAD_LOCK,))
        batch = _begin(connection, month, run_key)
        _bound_source(connection, month, manifest)
        if batch['status'] == 'SUCCEEDED':
            return batch

        run_id = batch['id']
        totals = connection.execute('''SELECT count(*) AS input, count(*) FILTER (WHERE reject_reason IS NOT NULL) AS rejected,
            count(*) FILTER (WHERE reject_reason IS NULL AND dedup_rank > 1) AS within_batch,
            count(*) FILTER (WHERE reject_reason IS NULL AND dedup_rank = 1 AND f.batch_month <> %s) AS cross_batch,
            count(*) FILTER (WHERE reject_reason IS NULL AND dedup_rank = 1 AND (f.id IS NULL OR f.batch_month = %s)) AS accepted
            FROM staging.staging_trips s LEFT JOIN warehouse.fact_trips f ON f.fingerprint = s.fingerprint
            WHERE s.run_key = %s''', (month, month, run_key)).fetchone()
        duplicate = totals['within_batch'] + totals['cross_batch']
        reconcile_counts(manifest['sample_row_count'], totals['accepted'], totals['rejected'], duplicate)
        if (totals['input'] != manifest['sample_row_count'] or totals['rejected'] != quality['rejected_rows']
                or totals['within_batch'] != quality['within_batch_duplicates']):
            raise DataContractError('staged row accounting differs from the classified source')

        fields = ', '.join(FACT_FIELDS)
        inserted = connection.execute(f'''INSERT INTO warehouse.fact_trips (batch_month, pickup_date, pickup_hour, {fields})
            SELECT %s, pickup_at::date, extract(hour FROM pickup_at)::smallint, {fields}
            FROM staging.staging_trips WHERE run_key = %s AND reject_reason IS NULL AND dedup_rank = 1
            ORDER BY source_row ON CONFLICT (fingerprint) DO NOTHING''', (month, run_key)).rowcount
        fact_count = connection.execute('SELECT count(*) AS total FROM warehouse.fact_trips WHERE batch_month = %s', (month,)).fetchone()['total']
        if fact_count != totals['accepted']:
            raise DataContractError('warehouse month has fact fingerprints outside the bound sample; no fact or audit changes were committed')
        connection.execute('''INSERT INTO audit.etl_rejected_records (run_id, source_row, reason, record)
            SELECT %s, source_row, reject_reason, record FROM staging.staging_trips
            WHERE run_key = %s AND reject_reason IS NOT NULL''', (run_id, run_key))
        metrics = quality | {'accepted_unique': totals['accepted'], 'duplicates': duplicate,
                             'cross_batch_duplicates': totals['cross_batch'], 'inserted_records': inserted}
        connection.cursor().executemany('INSERT INTO audit.etl_data_quality_metrics VALUES (%s, %s, %s)',
                                        [(run_id, key, value) for key, value in sorted(metrics.items())])
        batch = connection.execute('''UPDATE audit.etl_batch_runs SET status = 'SUCCEEDED', input_count = %s,
            accepted_count = %s, rejected_count = %s, duplicate_count = %s, inserted_count = %s,
            source_url = %s, source_filename = %s, source_sha256 = %s, source_row_count = %s,
            sample_sha256 = %s, dataset_fingerprint = %s, error_message = NULL,
            finished_at = statement_timestamp(), duration_seconds = extract(epoch FROM statement_timestamp() - started_at)
            WHERE id = %s RETURNING *''', (totals['input'], totals['accepted'], totals['rejected'], duplicate, inserted,
                                          manifest['source_url'], manifest['source_filename'], manifest['source_sha256'],
                                          manifest['source_row_count'], manifest['sample_sha256'], manifest['dataset_fingerprint'], run_id)).fetchone()
        connection.execute('DELETE FROM staging.staging_trips WHERE run_key = %s', (run_key,))
        return batch


def verify_batch(dsn, month, run_key):
    with connect(dsn, row_factory=dict_row) as connection:
        batch = connection.execute(BATCH_SELECT, (run_key,)).fetchone()
        if not batch or batch['batch_month'] != month or batch['status'] != 'SUCCEEDED':
            raise DataContractError('batch has no successful warehouse audit record')
        reconcile_counts(batch['input_count'], batch['accepted_count'], batch['rejected_count'], batch['duplicate_count'])
        fact_count = connection.execute('SELECT count(*) AS total FROM warehouse.fact_trips WHERE batch_month = %s', (month,)).fetchone()['total']
        rejected_count = connection.execute('SELECT count(*) AS total FROM audit.etl_rejected_records WHERE run_id = %s', (batch['id'],)).fetchone()['total']
        if fact_count != batch['accepted_count'] or rejected_count != batch['rejected_count']:
            raise DataContractError('warehouse facts or rejected rows differ from the audit record')
        return batch


def refresh_analytics(dsn, month):
    with connect(dsn) as connection:
        connection.execute('SELECT pg_advisory_xact_lock(%s)', (REFRESH_LOCK,))
        connection.execute('REFRESH MATERIALIZED VIEW CONCURRENTLY analytics.hourly_zone_demand')
        return connection.execute('SELECT coalesce(sum(trip_count), 0)::bigint FROM analytics.hourly_zone_demand WHERE batch_month = %s', (month,)).fetchone()[0]


def export_month(dsn, month):
    with connect(dsn) as connection:
        rows = connection.execute(CUBE_QUERY + ' WHERE batch_month = %s ORDER BY 1, 2, 3, 4, 5', (month,)).fetchall()
    return [[date.strftime('%Y-%m'), zone, weekday, hour, payment, trips, float(distance), duration, float(fare), float(total)]
            for date, zone, weekday, hour, payment, trips, distance, duration, fare, total in rows]


def _digest_query(connection, statement, digest):
    count = 0
    with connection.cursor(name='trip_pulse_digest') as cursor:
        cursor.itersize = 8192
        cursor.execute(statement)
        for row in cursor:
            digest.update(json.dumps(row, separators=(',', ':'), default=str).encode('utf-8'))
            digest.update(b'\n')
            count += 1
    return count


def snapshot(dsn=None):
    facts = hashlib.sha256()
    analytics = hashlib.sha256()
    with connect(dsn) as connection:
        connection.execute('SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY')
        fact_query = f'''SELECT id, batch_month, pickup_date, pickup_hour, {", ".join(FACT_FIELDS)}
                         FROM warehouse.fact_trips ORDER BY fingerprint'''
        count = _digest_query(connection, fact_query, facts)
        rows = _digest_query(connection, CUBE_QUERY + ' ORDER BY 1, 2, 3, 4, 5', analytics)
        analytics.update(b'\n[materialized hourly demand]\n')
        _digest_query(connection, 'SELECT * FROM analytics.hourly_zone_demand ORDER BY 1, 2, 3, 4', analytics)
    return {'fact_count': count, 'fact_sha256': facts.hexdigest(), 'analytics_rows': rows, 'analytics_sha256': analytics.hexdigest()}
