# Install and start

Use Docker with Compose, Python 3.11+ and around 6–8 GiB available to the engine for the full stack. Use native Linux or Ubuntu WSL for the Bash toolkit. Enable Docker Desktop integration for your WSL distribution if its Docker client cannot reach the engine. PowerShell can run the Compose commands with Docker Desktop directly.

```bash
python scripts/init_env.py --historical-only
docker compose --profile monitoring up -d --build --wait --wait-timeout 240
```

For an existing checkout keep its .env and existing database volume. Run `python scripts/init_env.py --add-monitoring` once to append the Grafana credential if missing, then start the profile. Copy old container-local Airflow task logs privately before recreating the first upgraded Airflow container if you need to retain them. Future task logs use a named volume. Read the new Airflow admin credential privately using the [existing operations runbook](../runbooks/operations.md). Linux users can start with `bash scripts/operations/start_platform.sh`.

| Setting | Purpose |
| --- | --- |
| `TRIPPULSE_DB_PASSWORD`, `TRIPPULSE_READER_PASSWORD`, `TRIPPULSE_AIRFLOW_DB_PASSWORD` | Generated owner, reader and Airflow database passwords. Retain existing values for the existing volume. |
| `TRIPPULSE_AIRFLOW_JWT_SECRET`, `TRIPPULSE_AIRFLOW_FERNET_KEY` | Generated Airflow secrets. |
| `TRIPPULSE_GRAFANA_ADMIN_PASSWORD` | Initial admin login. A preexisting Grafana volume preserves its current login. |
| `TRIPPULSE_DB_PORT`, `TRIPPULSE_API_PORT`, `TRIPPULSE_AIRFLOW_PORT`, `TRIPPULSE_WEB_PORT` | Loopback defaults 5434, 8080, 8088 and 4173. |
| `TRIPPULSE_PROMETHEUS_PORT`, `TRIPPULSE_GRAFANA_PORT`, `TRIPPULSE_ALERTMANAGER_PORT` | Loopback defaults 9090, 3000 and 9093. |
| `TRIPPULSE_RUNTIME_DIR`, `TRIPPULSE_AIRFLOW_UID` | Default `./.runtime` and Airflow execution UID. Create alternate work directories and make them writable by Airflow before starting. |
| `TRIPPULSE_HISTORICAL_ONLY`, `TRIPPULSE_FIXTURE_DIR` | Historical schedule and optional fixture path. Use fixtures with a separate warehouse. |
| `TRIPPULSE_AIRFLOW_MEMORY`, `TRIPPULSE_AIRFLOW_CPUS` | Default 4 GiB and 4 CPU equivalents. |
| `TRIPPULSE_POSTGRES_MEMORY`, `TRIPPULSE_POSTGRES_CPUS` | Default 1 GiB and 2 CPU equivalents. |
| `TRIPPULSE_API_MEMORY`, `TRIPPULSE_API_CPUS` | Default 768 MiB and 2 CPU equivalents. |

Keep .env local and access-restricted. Script-only settings are listed in the [Bash reference](bash-scripts.md).
