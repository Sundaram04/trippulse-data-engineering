# Grafana dashboards

Open [Grafana](http://localhost:3000). Sign in as `admin` with the generated local password and open **Dashboards → TripPulse Operations**. The dashboards and the Prometheus datasource are provisioned from the repository.

| Dashboard | What to inspect |
| --- | --- |
| [Infrastructure Overview](http://localhost:3000/d/trippulse-infrastructure) | Linux CPU, memory and writable disk utilization, availability, sampled process restarts and uptime. |
| [Application Monitoring](http://localhost:3000/d/trippulse-application) | Spring readiness, actual request and error rates, p95 latency, JVM memory, threads and process CPU. |
| [Data Pipeline Monitoring](http://localhost:3000/d/trippulse-pipeline) | Latest run status, successful/failed/running and retry-state task counts, duration and last success. |

Observed restarts count changes in process start across the scrape window. Fast restarts can occur between scrapes. Run `bash scripts/operations/platform_status.sh` for the current container’s Docker restart count. That counter resets when Docker recreates the container.

Request an API endpoint such as `/api/v1/trips?page=0&size=1` and run a fixture DAG to populate workload panels. The dashboard leaves a series empty until its underlying metric exists.
