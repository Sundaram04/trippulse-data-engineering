# INC-003 · Airflow task failure

**Scenario and cause.** Hide the January fixture in the disposable lab’s writable runtime directory. The first stage reports a missing source, retries and ultimately fails. Keep the file hidden until the run becomes failed and the alert fires.

```bash
test "$COMPOSE_PROJECT_NAME" = trippulse-platform-incident
docker compose exec -T airflow sh -ec 'test "$TRIPPULSE_FIXTURE_DIR" = /opt/trippulse/work/incident-fixtures; cd "$TRIPPULSE_FIXTURE_DIR"; mv yellow_tripdata_2024-01.parquet yellow_tripdata_2024-01.parquet.drill'
now=$(date -u +%s)
start=$(date -u -d 2024-02-01 +%s)
logical=$(date -u -d "@$((start + now % 8640000))" +%Y-%m-%dT%H:%M:%S+00:00)
run="manual__incident-003-$now"
docker compose exec -T airflow airflow dags trigger nyc_taxi_monthly_etl --run-id "$run" --logical-date "$logical" --conf '{"month":"2024-01","sample_size":12}'
docker compose exec -T airflow airflow dags list-runs nyc_taxi_monthly_etl --limit 4
```

The calculated logical date stays within the historical DAG window, and the `manual__` run ID prefix lets the Airflow task context classify the execution as manual. Open the run’s **check_source_availability** attempt logs in the Airflow Grid view. The source path is reported as unavailable. Check `trippulse_airflow_tasks{state="failed"}` in Prometheus and wait for `AirflowPipelineFailure`. A temporary retry is initially visible as `up_for_retry`.

```bash
docker compose exec -T airflow sh -ec 'cd "$TRIPPULSE_FIXTURE_DIR"; mv yellow_tripdata_2024-01.parquet.drill yellow_tripdata_2024-01.parquet'
docker compose exec -T airflow airflow tasks clear nyc_taxi_monthly_etl --start-date "$logical" --end-date "$logical" --task-regex '^check_source_availability$' --downstream --yes
docker compose exec -T airflow airflow dags list-runs nyc_taxi_monthly_etl --limit 4
```

Verify that the same run finishes success, the log’s failure cause has cleared and the dashboard shows 15 successful tasks. Prevent this class of incident with source checks, believable scheduler alerts and artifact retention.
