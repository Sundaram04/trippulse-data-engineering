# Alerting and local demonstration

Alert rules live in `monitoring/prometheus/alerts.yml`. Edit thresholds/holds there, validate with promtool and restart Prometheus to apply. Alertmanager groups alerts in its local UI and has no external notification receivers.

```bash
docker compose --profile monitoring exec -T prometheus promtool check config /etc/prometheus/prometheus.yml
docker compose --profile monitoring exec -T prometheus promtool test rules /etc/prometheus/alerts.test.yml
```

| Alert | Trigger and hold | Severity | First response |
| --- | --- | --- | --- |
| SpringBootUnavailable | API readiness probe 0 for 1m | Critical | Inspect backend and PostgreSQL health and logs. |
| PostgreSQLUnavailable | `pg_up=0` for 1m | Critical | Check database health, volume and exporter authentication. |
| PrometheusTargetDown | `up=0` for 1m | Warning | Check the target error, endpoint, Docker DNS and upstream process. |
| GrafanaUnavailable | Grafana probe 0 for 1m | Warning | Check Grafana logs, internal health and data volume. |
| HighCPUUtilization | Non-idle CPU >85% for 5m | Warning | Check host/container CPU and correlate with Spark. |
| HighMemoryUtilization | Linux memory >90% used for 5m | Warning | Inspect current usage, OOM events and container limits. |
| HighDiskUtilization | Writable persistent filesystem >85% used for 5m | Warning | Inspect df, du, Docker disk and growing directories. |
| ExcessiveHTTP5xx | At least 5 server errors and 10 requests in 5m, held for 2m | Critical | Correlate routes with API and database errors. |
| HighAPILatency | API p95 >750 ms and at least 10 requests in 5m, held for 2m | Warning | Inspect slow routes, connection pool, queries and CPU. |
| AirflowPipelineFailure | Latest run or a latest-run task failed for 1m | Critical | Inspect the affected attempt, correct the cause and clear the task. |
| AirflowComponentUnhealthy | Component or metadata query unhealthy for 1m | Warning | Compare Airflow JSON, logs and metadata connectivity. |

Follow the [isolated API outage drill](../incidents/INC-002-api-unavailable.md). Use [Prometheus Alerts](http://localhost:9090/alerts) and [Alertmanager](http://localhost:9093) on the selected lab ports. Expect pending, firing, then recovery. A fully offline Prometheus cannot evaluate its own outage. The shell checks also probe Prometheus readiness.
