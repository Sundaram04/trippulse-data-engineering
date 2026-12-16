# INC-001 · PostgreSQL unavailable

**Scenario and cause.** The operator stops the database in the isolated fixture stack. Spring’s readiness query and Airflow metadata become unavailable. The PostgreSQL exporter can stay reachable while `pg_up` drops to 0.

```bash
docker compose stop postgres
bash scripts/monitoring/service_health_check.sh
curl -i "http://127.0.0.1:$TRIPPULSE_API_PORT/api/v1/health"
docker compose logs --tail 30 postgres backend
curl -fsS -G --data-urlencode 'query=pg_up' "http://127.0.0.1:$TRIPPULSE_PROMETHEUS_PORT/api/v1/query"
```

Expect an unavailable database and readiness HTTP 503 or a brief health timeout. Let `PostgreSQLUnavailable` hold for one minute. Check Prometheus Alerts and confirm the warehouse dependency before touching the API container.

```bash
docker compose start postgres
docker compose exec -T postgres pg_isready -h 127.0.0.1 -U trippulse -d trippulse
curl -fsS --retry 20 --retry-delay 3 --retry-all-errors "http://127.0.0.1:$TRIPPULSE_API_PORT/api/v1/health"
bash scripts/monitoring/application_health_check.sh
```

Verify PostgreSQL is healthy, API readiness is back to 200 and `pg_up=1`. Airflow standalone can keep its API running after the scheduler and DAG processor have exited on a metadata error. If their component metrics stay at 0 once PostgreSQL recovers, inspect the Airflow logs, run `bash scripts/operations/restart_service.sh airflow`, then repeat the application checks. Wait for alert resolution. Prevent repeat incidents with maintenance sequencing and dependency-aware availability checks.
