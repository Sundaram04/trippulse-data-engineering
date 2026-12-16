# Operations runbook

## Start the services

~~~bash
python scripts/init_env.py --historical-only
docker compose up -d --build --wait postgres airflow backend
docker compose ps -a
~~~

The host creates .env once using random per-service credentials. Keep its credentials with the PostgreSQL volume. PostgreSQL, Airflow and Spring Boot ports bind to loopback. Open [Airflow](http://localhost:8088) and [Swagger](http://localhost:8080/swagger-ui.html). The Airflow standalone container creates the local admin credential in the private `/opt/airflow/private/simple_auth_manager_passwords.json` file before startup. Read it privately with `docker compose exec -T airflow cat /opt/airflow/private/simple_auth_manager_passwords.json`. Downloaded files and run output are stored under .runtime.

Historical-only mode scopes the schedule to the reproducible 2024 backfill. For an operational schedule, set TRIPPULSE_HISTORICAL_ONLY=0 before starting Airflow. The scheduled mapping allows two months for TLC publication after the month covered by the Airflow data interval. If publication is delayed beyond that window, inspect source availability and rerun the failed stage when the file appears.

## Run a month or the full backfill

~~~bash
docker compose exec -T airflow airflow dags trigger nyc_taxi_monthly_etl --logical-date 2024-01-15T00:00:00+00:00 --conf '{"month":"2024-01"}'
docker compose exec -T airflow airflow dags list-runs nyc_taxi_monthly_etl -o table
~~~

The six historical months are Airflow backfills from January through June 2024. In historical-only mode, use a distinct logical date inside the DAG's January–June window for each manual execution. A later logical date can produce a run with no task instances. The verifier creates an initial and a second backfill against one database and waits for the task and audit results.

~~~bash
docker compose exec -T airflow python scripts/backfill.py --output /opt/trippulse/work/reconciliation.json
~~~

Airflow can reuse its display run ID for a historical interval. The verifier assigns each backfill an independent verification_group in the DAG run configuration for separate warehouse audit rows. If you create backfills directly in Airflow, use a distinct verification_group for each new execution and keep the group when retrying failed tasks.

For a fixture rehearsal use a separate disposable stack created with python scripts/init_env.py --historical-only --fixtures. Use --single-month 2024-01 --sample-size 12 with the verifier. Fixture fingerprints and official source fingerprints are incompatible for the same batch month by design.

## Investigate a failure and recover

1. Run docker compose ps -a. Inspect the failing Airflow task log for the month and run ID. Check airflow dags list-import-errors if the DAG has not registered. Troubleshoot source errors using the official links and the source pin manifest.
2. Verify .env belongs to the database volume if authentication fails. If a container startup fails, check port conflicts and available Docker disk and memory.
3. Correct the named error. Clear the failed task and downstream tasks from the Airflow task view. Start a new execution of the same batch if the old local artifacts are gone.
4. The fact transaction writes new facts and classifies reject and duplicate outcomes together. A transaction error rolls back that work. Staging is keyed to the run and can be regenerated. A new execution of the same file and sample does not insert committed facts again.
5. If a checksum or declared sampling method changes, verify the changed input. Examine both source signatures before attempting a replacement. Use a separate warehouse for changed-source experiments.

~~~sql
SELECT b.run_key, r.reason, count(*) AS rejected_rows
FROM audit.etl_rejected_records r
JOIN audit.etl_batch_runs b ON b.id = r.run_id
WHERE b.batch_month = DATE '2024-01-01'
GROUP BY b.run_key, r.reason ORDER BY b.run_key, rejected_rows DESC;
~~~

Individual reject payloads remain private. Compare inserted_count between executions and compare fact_count, fact_sha256 and analytics_sha256 across the backfill and rerun. Keep each evidence file with its execution ID.

## Measure, validate and export

~~~bash
docker compose exec -T airflow bash scripts/test_pipeline.sh
mvn -B -f backend/pom.xml verify
python scripts/test_evidence.py
docker compose exec -T airflow python -m etl benchmark --output /opt/trippulse/work/performance.json
docker compose exec -T airflow python scripts/export_release.py --api http://backend:8080 --reconciliation /opt/trippulse/work/reconciliation.json --benchmark /opt/trippulse/work/performance.json --testing /opt/trippulse/work/testing.json --output /opt/trippulse/work/release
~~~

The Python verification creates an isolated database on a fresh stack. Java tests require Docker for Testcontainers. Copy the measured .runtime/release contents into frontend/public/data. In frontend, run npm ci, then run npm run test:e2e with TRIPPULSE_REAL_SNAPSHOT=1, and run npm run build. Record the Playwright evidence and validate the release as in the full workflow. Run docker compose up -d --build frontend to serve it locally.

## Deploy or reuse a validated snapshot

Use **Full TLC Backfill and Release** to generate and publish a new official release. **GitHub Pages Deployment** accepts the run ID of a successful full run and reuses its unexpired snapshot. Check the deploy job URL and the public dashboard.

[Full workflow](https://github.com/Sundaram04/trippulse-data-engineering/actions/workflows/full-etl.yml) · [Deploy workflow](https://github.com/Sundaram04/trippulse-data-engineering/actions/workflows/pages.yml)
