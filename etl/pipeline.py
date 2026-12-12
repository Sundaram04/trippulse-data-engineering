"""Shared stage entry points for Airflow and the local command line."""

import hashlib
import json
import logging
import os
from dataclasses import dataclass
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path
from time import perf_counter

from . import loading
from .extraction import (
    EXTRAS, SAMPLING_METHOD, TLC_HOST, TYPES, ZONE_URL, DataContractError, atomic_json,
    check_available, copy_verified, file_sha256, inspect_source, load_zones, sample_month, source_filename,
)
from .transformation import deduplicate, transform
from .validation import quality_metrics

LOG = logging.getLogger(__name__)


def _read(path):
    return json.loads(path.read_text(encoding='utf-8'))


@lru_cache
def _source_pins():
    return _read(loading.ROOT / 'data/manifests/tlc-yellow-2024-h1.json')


def parse_month(value):
    if isinstance(value, date):
        if value.day == 1 and not isinstance(value, datetime):
            return value
    elif isinstance(value, str):
        if len(value) == 7:
            try:
                return date.fromisoformat(value + '-01')
            except ValueError:
                pass
        elif len(value) == 10:
            try:
                month = date.fromisoformat(value)
                if month.day == 1:
                    return month
            except ValueError:
                pass
    raise DataContractError('month must identify the first day of a month in YYYY-MM or YYYY-MM-01 format')


@dataclass(frozen=True)
class Batch:
    month: date
    run_key: str
    sample_size: int
    work_dir: Path
    fixture_dir: Path | None
    dsn: str | None

    @property
    def root(self):
        key = hashlib.sha256(self.run_key.encode('utf-8')).hexdigest()[:20]
        return self.work_dir / 'runs' / self.month.strftime('%Y-%m') / key

    def path(self, filename):
        return self.root / filename

    def sources(self):
        trip_file = source_filename(self.month)
        files = (trip_file, 'taxi_zone_lookup.csv')
        if self.fixture_dir:
            return [(str(self.fixture_dir / filename), self.root / 'source' / filename, None) for filename in files]
        pins = _source_pins()
        trip_pin = pins['batches'].get(self.month.strftime('%Y-%m'), {}).get('sha256')
        return [(f'{TLC_HOST}/trip-data/{trip_file}', self.work_dir / 'raw' / trip_file, trip_pin),
                (ZONE_URL, self.work_dir / 'raw' / files[1], pins['taxi_zone_lookup']['sha256'])]


def _availability(batch):
    loading.begin_batch(batch.dsn, batch.month, batch.run_key)
    for locator, path, _ in batch.sources():
        check_available(str(path) if path.is_file() and path.stat().st_size > 0 and not batch.fixture_dir else locator)
    return {'sources': 2}


def _download(batch):
    artifacts = []
    for locator, path, pin in batch.sources():
        digest = file_sha256(path) if path.is_file() and path.stat().st_size > 0 and not batch.fixture_dir else None
        if digest is None or (pin is not None and digest != pin):
            digest = copy_verified(locator, path, expected_sha256=pin)
        artifacts.append({'filename': path.name, 'sha256': digest, 'bytes': path.stat().st_size})
    atomic_json(batch.path('download.json'), artifacts)
    return {'downloaded_sources': len(artifacts)}


def _integrity(batch):
    artifacts = _read(batch.path('download.json'))
    for (_, path, pin), evidence in zip(batch.sources(), artifacts, strict=True):
        digest = file_sha256(path)
        if evidence['sha256'] != digest or evidence['bytes'] != path.stat().st_size or (pin is not None and digest != pin):
            raise DataContractError(f'downloaded artifact changed or failed checksum verification: {path.name}')
    load_zones(batch.sources()[1][1])
    return {'verified_sources': len(artifacts)}


def _schema(batch):
    actual = inspect_source(batch.sources()[0][1])
    if batch.fixture_dir is None:
        expected = _source_pins()['batches'].get(batch.month.strftime('%Y-%m'), {}).get('source_row_count')
        if expected is not None and expected != actual['source_row_count']:
            raise DataContractError(f'official source expected {expected} records, found {actual["source_row_count"]}')
    atomic_json(batch.path('schema.json'), actual)
    return {'original_rows': actual['source_row_count'], 'additional_columns': actual['additional_columns']}


def _sample(batch):
    source, path, _ = batch.sources()[0]
    schema = _read(batch.path('schema.json'))
    columns = tuple(TYPES) + tuple(field for field in EXTRAS if field in schema['columns'])
    raw_artifacts = _read(batch.path('download.json'))
    if file_sha256(path) != raw_artifacts[0]['sha256']:
        raise DataContractError('source changed between integrity verification and sampling')
    sample_sha = sample_month(path, batch.path('sample.parquet'), batch.month, batch.sample_size, columns)
    signature = {'source_sha256': raw_artifacts[0]['sha256'], 'zone_sha256': raw_artifacts[1]['sha256'],
                 'source_row_count': schema['source_row_count'], 'sample_row_count': batch.sample_size,
                 'sampling_method': SAMPLING_METHOD, 'sample_sha256': sample_sha}
    manifest = signature | {'batch_month': batch.month.isoformat(), 'run_key': batch.run_key,
                            'source_url': source if not batch.fixture_dir else f'fixture:{path.name}',
                            'source_filename': path.name, 'processing_date': datetime.now(timezone.utc).isoformat(),
                            'physical_schema': schema['physical_schema'], 'profile': 'fixture' if batch.fixture_dir else 'official',
                            'dataset_fingerprint': hashlib.sha256(json.dumps(signature, sort_keys=True).encode()).hexdigest()}
    atomic_json(batch.path('manifest.json'), manifest)
    return {'sampled_rows': batch.sample_size, 'dataset_fingerprint': manifest['dataset_fingerprint']}


def _transform(batch):
    zones = load_zones(batch.sources()[1][1])
    transform(batch.path('sample.parquet'), batch.path('transformed.parquet'), batch.month, [zone[0] for zone in zones])
    return {'sampled_rows': batch.sample_size, 'processing_engine': 'PySpark'}


def _quality(batch):
    metrics = quality_metrics(batch.path('transformed.parquet'), batch.sample_size)
    atomic_json(batch.path('quality.json'), metrics)
    return metrics


def _dedupe(batch):
    metrics = _read(batch.path('quality.json'))
    counts = deduplicate(batch.path('transformed.parquet'), batch.path('ranked.parquet'), metrics)
    atomic_json(batch.path('quality.json'), metrics | counts)
    return counts


def _staging(batch):
    count = loading.stage_trips(batch.dsn, batch.month, batch.run_key, batch.path('ranked.parquet'))
    if count != batch.sample_size:
        raise DataContractError(f'staging count {count} differs from requested sample {batch.sample_size}')
    return {'staged_rows': count}


def _dimensions(batch):
    count = loading.load_dimensions(batch.dsn, batch.run_key, load_zones(batch.sources()[1][1]))
    return {'taxi_zones': count}


def _facts(batch):
    row = loading.load_facts(batch.dsn, batch.month, batch.run_key, _read(batch.path('manifest.json')), _read(batch.path('quality.json')))
    return {'accepted_rows': row['accepted_count'], 'inserted_rows': row['inserted_count']}


def _reconcile(batch):
    row = loading.verify_batch(batch.dsn, batch.month, batch.run_key)
    return {field: row[field] for field in ('input_count', 'accepted_count', 'rejected_count', 'duplicate_count', 'inserted_count')}


def _refresh(batch):
    count = loading.refresh_analytics(batch.dsn, batch.month)
    audit = loading.verify_batch(batch.dsn, batch.month, batch.run_key)
    if count != audit['accepted_count']:
        raise DataContractError(f'analytical hourly trip count {count} differs from verified warehouse facts')
    return {'analytics_trip_count': count}


def _export(batch):
    rows = loading.export_month(batch.dsn, batch.month)
    path = batch.path('dashboard-data.json')
    atomic_json(path, {'month': batch.month.strftime('%Y-%m'), 'cube': rows})
    return {'cube_rows': len(rows), 'cube_sha256': file_sha256(path)}


def _report(batch):
    row = loading.verify_batch(batch.dsn, batch.month, batch.run_key)
    audit = row | {'batch_month': row['batch_month'].isoformat(), 'duration_seconds': float(row['duration_seconds']),
                   'started_at': row['started_at'].isoformat(), 'finished_at': row['finished_at'].isoformat(),
                   'execution_seconds': round((datetime.now(timezone.utc) - row['started_at']).total_seconds(), 3)}
    return audit


_OPERATIONS = {
    'check_source_availability': _availability, 'download_monthly_dataset': _download, 'verify_file_integrity': _integrity,
    'validate_schema': _schema, 'sample_input_records': _sample, 'execute_pyspark_transformations': _transform,
    'validate_data_quality': _quality, 'remove_duplicates': _dedupe, 'load_staging_tables': _staging,
    'load_dimension_tables': _dimensions, 'load_fact_tables': _facts, 'reconcile_batch_results': _reconcile,
    'refresh_analytics': _refresh, 'export_dashboard_data': _export, 'generate_execution_report': _report,
}
STAGES = tuple(_OPERATIONS)


def execute_stage(stage, month, run_key, sample_size=200000, *, work_dir=None, dsn=None, fixture_dir=None):
    if stage not in _OPERATIONS:
        raise DataContractError(f'unrecognized stage {stage}')
    if not isinstance(run_key, str) or not run_key.strip() or len(run_key.encode('utf-8')) > 512:
        raise DataContractError('run key must contain 1–512 bytes of non-blank text')
    if isinstance(sample_size, bool) or not isinstance(sample_size, int) or sample_size < 1:
        raise DataContractError('sample size must be a positive integer')
    fixture_dir = fixture_dir or os.getenv('TRIPPULSE_FIXTURE_DIR')
    batch = Batch(parse_month(month), run_key, sample_size,
                  Path(work_dir or os.getenv('TRIPPULSE_WORK_DIR', '.runtime')).resolve(),
                  Path(fixture_dir).resolve() if fixture_dir else None, dsn)
    batch.root.mkdir(parents=True, exist_ok=True)
    started = perf_counter()
    result = _OPERATIONS[stage](batch)
    seconds = round(perf_counter() - started, 3)
    atomic_json(batch.path(f'stage-{stage}.json'), {'stage': stage, 'elapsed_seconds': seconds})
    LOG.info(json.dumps({'event': 'etl_stage_completed', 'stage': stage, 'month': batch.month.isoformat(),
                         'run_key': run_key, 'elapsed_seconds': seconds, 'result': result}))
    if stage == 'generate_execution_report':
        operations = [_read(batch.path(f'stage-{name}.json')) for name in STAGES]
        atomic_json(batch.path('execution-report.json'), result | {'stages': operations})
    return result


def record_failure(month, run_key, error, *, dsn=None):
    loading.fail_batch(dsn, parse_month(month), run_key, error)
    LOG.error(json.dumps({'event': 'etl_batch_failed', 'month': str(month), 'run_key': run_key, 'error': str(error)}))


def run_batch(month, run_key, sample_size=200000, **options):
    try:
        for stage in STAGES:
            result = execute_stage(stage, month, run_key, sample_size, **options)
        return result
    except Exception as error:
        try:
            record_failure(month, run_key, error, dsn=options.get('dsn'))
        except Exception:
            LOG.exception('failure audit could not be stored')
        raise
