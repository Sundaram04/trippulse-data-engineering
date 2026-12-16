# Script reference

Use native Linux/WSL, Bash, coreutils, GNU procps, curl and Python 3. Docker Compose must be accessible to the host account for service checks.

```bash
bash scripts/operations/start_platform.sh
bash scripts/operations/platform_status.sh
bash scripts/monitoring/system_health_check.sh
bash scripts/monitoring/disk_monitor.sh /var
bash scripts/monitoring/service_health_check.sh
bash scripts/monitoring/application_health_check.sh
bash scripts/monitoring/generate_health_report.sh
bash scripts/operations/restart_service.sh backend
bash scripts/operations/backup_postgres.sh
bash scripts/operations/verify_backup.sh backups/trippulse-TIMESTAMP-SUFFIX.dump
bash scripts/operations/stop_platform.sh
```

| Setting | Purpose |
| --- | --- |
| `TRIPPULSE_CPU_WARN` / `TRIPPULSE_CPU_CRIT` | 80 / 95 percent over a one-second sample. |
| `TRIPPULSE_MEMORY_WARN` / `TRIPPULSE_MEMORY_CRIT` | 80 / 95 percent. |
| `TRIPPULSE_DISK_WARN` / `TRIPPULSE_DISK_CRIT` | 80 / 90 percent. |
| `TRIPPULSE_DISK_PATH`, `TRIPPULSE_PROC_ROOT` | Checkout filesystem and Linux /proc by default. |
| `TRIPPULSE_HEALTH_TIMEOUT`, `TRIPPULSE_WAIT_TIMEOUT` | Default 8-second individual health timeout and 240-second startup/restart wait. |
| `TRIPPULSE_API_HEALTH_URL`, `TRIPPULSE_PROMETHEUS_HEALTH_URL`, `TRIPPULSE_GRAFANA_HEALTH_URL`, `TRIPPULSE_AIRFLOW_HEALTH_URL` | Override local health endpoints. Defaults derive published ports from Compose. |
| `TRIPPULSE_LOG_DIR`, `TRIPPULSE_BACKUP_DIR` | Defaults `logs/` and `backups/`. |
| `COMPOSE_PROJECT_NAME`, `COMPOSE_ENV_FILES` | Select a lab project and separate .env. |

Exit status 0 is healthy, 1 warning/starting, 2 critical or unhealthy, 3 unknown/tool absent, and 64 invalid configuration or usage. Critical failures take precedence over unknown checks in a combined report. A stopped or missing resource is explicitly unavailable.
