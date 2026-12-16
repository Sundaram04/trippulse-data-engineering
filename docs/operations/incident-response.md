# Incident response and practice lab

Record UTC start time, impact, initial signal, investigation, action and verification. Use `logs/incidents/` for private notes. In a real incident, stabilize the dependency first, then verify from the outside using the API probe, warehouse query or a completed DAG. Attach a short, redacted timeline and document one preventive action.

## Launch the isolated incident lab

Run these commands in a separate terminal from the checkout. Choose unused loopback ports. Each drill assumes these environment settings.

```bash
mkdir -p .runtime/incident-lab
(cd .runtime/incident-lab && python ../../scripts/init_env.py --historical-only --fixtures)
export COMPOSE_PROJECT_NAME=trippulse-platform-incident
export COMPOSE_ENV_FILES=.runtime/incident-lab/.env
export TRIPPULSE_RUNTIME_DIR=./.runtime/incident-lab/.runtime
export TRIPPULSE_LOG_DIR="$PWD/.runtime/incident-lab/logs"
export TRIPPULSE_FIXTURE_DIR=/opt/trippulse/work/incident-fixtures
export TRIPPULSE_DB_PORT=25434 TRIPPULSE_API_PORT=28080 TRIPPULSE_AIRFLOW_PORT=28088
export TRIPPULSE_WEB_PORT=24173 TRIPPULSE_PROMETHEUS_PORT=29090
export TRIPPULSE_GRAFANA_PORT=23000 TRIPPULSE_ALERTMANAGER_PORT=29093
bash scripts/operations/start_platform.sh
docker compose exec -T airflow python -m etl fixtures --output "$TRIPPULSE_FIXTURE_DIR"
docker compose ps -a
```

Run a drill individually. Keep this project active until its recovery is verified. `bash scripts/operations/stop_platform.sh` stops it and retains evidence and volumes. The project name, bind directory, ports and environment file must be separate from the real warehouse.

- [INC-001 · PostgreSQL unavailable](../incidents/INC-001-postgres-unavailable.md)
- [INC-002 · Spring Boot API unavailable](../incidents/INC-002-api-unavailable.md)
- [INC-003 · Airflow task failure](../incidents/INC-003-airflow-task-failure.md)
- [INC-004 · High disk utilization](../incidents/INC-004-disk-pressure.md)
- [INC-005 · Container restart and data persistence](../incidents/INC-005-restart-and-persistence.md)
