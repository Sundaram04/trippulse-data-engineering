# Query performance evidence

On the GitHub-hosted PostgreSQL 17.9 warehouse, five warm-cache runs of the January JFK hourly query measured **3.478 ms median** with the composite index and **55.794 ms median** after removing it for the baseline. Both variants returned identical hourly counts for 9,666 qualifying trips. [Recorded execution plans](https://sundaram04.github.io/trippulse-data-engineering/data/evidence/performance.json)

The full run exports data/evidence/performance.json with PostgreSQL version, bound inputs, repeated execution times and complete EXPLAIN (ANALYZE, BUFFERS) plans. It compares equivalent query outputs with and without the composite batch-month, pickup-zone and pickup-time index in the same database. Index removal is rolled back.

Performance numbers describe the sampled warehouse and its execution conditions. Compare plan shape, buffers and medians. Cache warmth and runner load can affect execution time.

~~~bash
docker compose exec -T airflow python -m etl benchmark --output /opt/trippulse/work/performance.json
~~~
