# Troubleshooting

| Symptom | Next check |
| --- | --- |
| Compose fails during startup | Check engine access, port allocations, `docker compose --profile monitoring ps -a` and targeted logs. Pick a free host port if needed. |
| PostgreSQL is up but API returns 503 | Confirm migration success and reader access. Verify .env belongs to the volume. |
| Airflow HTTP 200 with unhealthy scheduler | Check JSON component fields, standalone logs and metadata connectivity. After a database outage, restart standalone if the scheduler or DAG processor remains down after PostgreSQL is healthy. |
| Prometheus target up with probe 0 | The scrape succeeded. Check dependency health with `probe_http_status_code` and API logs. |
| Grafana lacks workload series | Confirm datasource health, generate real API traffic and run a fixture DAG. Select matching time range and ports. |
| CPU/disk discrepancy on Windows | Compare Windows host values to the Docker engine Linux VM and underlying Docker storage. |
| Cron works only interactively | Check cron’s PATH, context, account, repo path and log permissions. |
| Memory and restarts correlate | Inspect Docker state and kernel OOM events before increasing a resource cap. |
