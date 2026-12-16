# Monitoring guide

Open [Prometheus Targets](http://localhost:9090/targets). Prometheus scrapes and evaluates every 15 seconds. The TSDB keeps seven days or approximately 512 MB of compacted blocks, plus write-ahead log and head data.

```bash
docker compose exec -T backend curl -fsS http://127.0.0.1:8081/actuator/prometheus
curl -fsS -G --data-urlencode 'query=probe_success' http://127.0.0.1:9090/api/v1/query
```

| Signal | Meaning |
| --- | --- |
| `up` | Endpoint scrape succeeded. This can be true while a monitored dependency is degraded. |
| `probe_success`, `probe_http_status_code`, `probe_duration_seconds` | HTTP readiness, status and duration for Spring, Grafana and frontend. Spring readiness includes a warehouse check. |
| `pg_up` | Exporter reached and authenticated to PostgreSQL. |
| `trippulse_airflow_component_healthy`, `trippulse_airflow_metadata_up` | API availability, scheduler/DAG processor/metadata health JSON, and independent metadata query success. |
| `trippulse_airflow_dag_state`, `trippulse_airflow_tasks` | One-hot run state and current task counts by displayed state for the most recently created run. Archived retry and clear attempts are excluded from these task counts. |
| `trippulse_airflow_run_duration_seconds` | Elapsed time once the latest created run has ended. |
| `trippulse_airflow_last_success_timestamp_seconds` | Most recent successful run end in Unix seconds. Absent until success. |
| `trippulse_airflow_task_retries` | Retained attempt numbers beyond one for the latest run. Clears can also contribute. |
| `node_cpu_seconds_total`, `node_load1`, `node_load5`, `node_load15`, `node_boot_time_seconds` | Linux CPU time by mode, scheduler load and boot time. CPU utilization derives from the idle rate. |
| `node_memory_MemAvailable_bytes`, `node_memory_MemTotal_bytes` | Reclaimable plus available bytes and total Linux memory. |
| `node_filesystem_avail_bytes`, `node_filesystem_size_bytes`, `node_filesystem_readonly` | Space available to unprivileged users, capacity, and write flag. |
| `process_start_time_seconds` | Sampled process start used for uptime and observed service restarts where available. |
| `http_server_requests_seconds_count`, `http_server_requests_seconds_sum`, `http_server_requests_seconds_bucket` | Request count, total duration, and cumulative duration buckets by route, method and status. Health probes are excluded from workload dashboard rates. |
| `jvm_memory_used_bytes`, `jvm_memory_max_bytes`, `jvm_threads_live_threads`, `jvm_threads_daemon_threads`, `jvm_threads_peak_threads`, `process_cpu_usage` | JVM memory by pool, thread counts and normalized recent process CPU. |

Stock exporters also emit their own diagnostics described in their /metrics HELP. Keep query strings, run IDs and identifiers out of metric labels.

On Docker Desktop, one Windows drive can appear under multiple Linux mountpoints. Match the device and mount labels, then verify capacity in PowerShell with `Get-PSDrive -Name C` before counting them as separate disks.

[Spring Boot metrics](https://docs.spring.io/spring-boot/reference/actuator/metrics.html) · [Airflow health semantics](https://airflow.apache.org/docs/apache-airflow/3.4.0/administration-and-deployment/logging-monitoring/check-health.html) · [Node Exporter](https://github.com/prometheus/node_exporter)
