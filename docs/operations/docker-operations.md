# Compose lifecycle

PostgreSQL readiness gates the migration. Airflow and Spring start after successful migration. Airflow also needs a healthy API, scheduler, DAG processor and metadata database. The monitoring services start independently, including during application startup, so upstream failures are visible.

```bash
docker compose --profile monitoring ps -a
docker compose --profile monitoring logs --tail 100 backend airflow postgres
bash scripts/operations/restart_service.sh backend
bash scripts/operations/stop_platform.sh
```

Long-running services use `unless-stopped`. A manual stop suppresses the engine restart policy. Migration is a one-shot. To remove containers only, use `docker compose --profile monitoring down` without the volumes flag. The existing `postgres_data` key and path remain. Other named volumes store Airflow task logs and its private admin credential, Prometheus history, Grafana state and Alertmanager state. The Airflow startup script writes the credential file privately before SimpleAuthManager initializes. The first upgraded Airflow container generates a new local login.

Service-to-service traffic stays on the bridge, and host ports use loopback. Backend, Airflow, frontend and monitor images use non-root execution where supported. PostgreSQL initializes with its stock entrypoint and then drops to its database account. Node Exporter uses restricted collectors with a read-only host mount and no published port. No service mounts the Docker socket.

Docker rotates stdout logs. Spring emits ECS structured request, status, severity and lifecycle events. Airflow writes persisted attempt logs and sanitized retry/failure events. Shell checks keep private health logs and reports. See [host rotation](linux-administration.md). Capture only necessary log excerpts and redact sensitive data before sharing.
