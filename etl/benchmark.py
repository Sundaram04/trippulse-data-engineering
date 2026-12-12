"""Measure one selective warehouse query with and without its composite index."""

from statistics import median

from .extraction import DataContractError
from .loading import LOAD_LOCK, connect

QUERY = '''SELECT extract(hour FROM pickup_at)::integer AS pickup_hour, count(*) AS trips
           FROM warehouse.fact_trips
           WHERE batch_month = %s AND pickup_zone_id = %s
           GROUP BY 1 ORDER BY 1'''


def benchmark(dsn=None, samples=5):
    if samples < 1:
        raise DataContractError('benchmark sample count must be positive')
    with connect(dsn) as connection:
        connection.execute('SELECT pg_advisory_xact_lock(%s)', (LOAD_LOCK,))
        connection.execute('ANALYZE warehouse.fact_trips')
        choice = connection.execute('''SELECT batch_month, pickup_zone_id, count(*) FROM warehouse.fact_trips
            GROUP BY 1, 2 ORDER BY 1, 3 DESC, 2 LIMIT 1''').fetchone()
        if choice is None:
            raise DataContractError('benchmark requires at least one warehouse trip')

        month, zone, qualified = choice
        parameters = (month, zone)
        indexed_result = connection.execute(QUERY, parameters).fetchall()
        indexed = _measure(connection, parameters, samples)
        connection.execute('SAVEPOINT drop_probe_index')
        try:
            connection.execute('DROP INDEX warehouse.fact_trips_month_zone_at_idx')
            baseline_result = connection.execute(QUERY, parameters).fetchall()
            baseline = _measure(connection, parameters, samples)
        finally:
            connection.execute('ROLLBACK TO SAVEPOINT drop_probe_index')
        if indexed_result != baseline_result:
            raise DataContractError('index benchmark changed query results')
        return {'month': month.isoformat(), 'pickup_zone_id': zone, 'qualifying_trips': qualified,
                'samples': samples, 'with_index': indexed, 'without_index': baseline,
                'with_index_median_ms': median(plan['Execution Time'] for plan in indexed),
                'without_index_median_ms': median(plan['Execution Time'] for plan in baseline),
                'equivalent_results': True, 'postgresql_version': connection.info.server_version,
                'method': 'One materializing warm-up per variant, then repeated EXPLAIN ANALYZE with buffers. '
                          'The baseline drops the index inside a rolled-back savepoint. Timings use a warm cache.'}


def _measure(connection, parameters, samples):
    statement = 'EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) ' + QUERY
    return [connection.execute(statement, parameters).fetchone()[0][0] for _ in range(samples)]
