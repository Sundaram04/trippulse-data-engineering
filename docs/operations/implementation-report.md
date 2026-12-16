# TripPulse operations implementation report

## Delivered

- Added a local Compose monitoring profile with Prometheus, Grafana, Alertmanager, Linux Node Exporter, PostgreSQL Exporter, Blackbox Exporter and an Airflow health and metadata exporter.
- Used internal Spring Boot Actuator and Micrometer for HTTP, JVM and process metrics. Shipped three Grafana dashboards and 11 severity-labelled Prometheus rules with local alert routing.
- Added Compose health checks and startup conditions, restart policies, memory/CPU limits, rotating container logs, persistent monitoring and Airflow state, and private Airflow admin setup. Spring request logs include bounded route, status, duration and request ID. Airflow logs attempt, retry and failure events.
- Added Linux health and lifecycle commands, timestamped reports, cron and logrotate templates, custom-format warehouse backup and network-isolated verification.
- Added five incident procedures, Bash and Compose regression checks, a dedicated CI job, and a PhonePe role gap analysis. The additional improvements are approval-only proposals.
- Fixed Airflow task parameter handling during the manual-run drill. The SDK's run type is already a string-valued enum; converting it with `str()` produced an enum name and caused TripPulse to reject valid manual month overrides. A regression test exercises the SDK enum.

## How to demonstrate

Follow [installation](installation.md) to launch the monitoring profile. [Architecture](architecture.md) shows service communication. [Dashboards](grafana-dashboards.md) and [monitoring guide](monitoring-guide.md) identify real data producers. [Alerting](alerting-guide.md) covers thresholds and live verification. The [Bash reference](bash-scripts.md) gives a command for every operator entry point. Use the separate [incident lab](incident-response.md) to exercise failures.

## Verification on 16 December 2026

| Check | Result |
| --- | --- |
| ETL and Airflow regression | 25 passed in the isolated fixture project, including the new SDK run-type regression. ETL line coverage 89.43%. PySpark emitted 30 deprecation warnings and a Py4J shutdown logging message after the successful run. |
| Java regression | 26 passed in Maven, including nine PostgreSQL Testcontainers tests. JaCoCo line coverage 96.76% (179/185). Host Java 26 compiled the Java 21 target. The Docker build used Java 21. |
| Frontend unit and build | Six passed. TypeScript and Vite built successfully. Vitest reported 100% of measured lines in its configured coverage scope. The existing Pages snapshot passed the release validator. |
| Browser regression | All five Playwright cases passed using Edge on a spare preview port and the existing validated snapshot. Earlier local launches hit the sandbox/port conflict and a temporary configuration loading error. |
| Linux toolkit | Thirteen deterministic Bash cases passed on Ubuntu WSL. A temporary Linux log rotated with mode 0600 and its content intact. The 8 MiB tmpfs drill observed 0%, 75% and 0% disk use. |
| Alert rule tests | Promtool passed startup configuration and all 11 rule tests, with hold and firing assertions. Alertmanager configuration validated. |
| Live monitoring | Prometheus discovered all ten scrapes. Measured PostgreSQL authentication, Spring JVM and HTTP metric availability, Linux memory, four Airflow health components and all three HTTP probes. Grafana queried real Prometheus samples and loaded all provisioned dashboards. |
| Airflow startup credential | The fresh admin credential mounted with mode 0600. The verification found no generated password line in Airflow container stdout. |
| Airflow incident | The fixture removal produced `FileNotFoundError`, a failed DAG and a firing alert. The local automated wait timed out. A targeted clear of the same run completed all 15 tasks, loaded four fixture facts and cleared the alert. The automated poll now counts successive attempts to tolerate a stalled local request. |
| Database, API and container incidents | The live Compose integration passed. PostgreSQL and API outages fired and resolved, and the API alert reached local Alertmanager. Nginx restarted under the engine policy. PostgreSQL retained four fixture facts on its named volume. The offline restore produced the same four facts and one audit row. The deliberate checksum mismatch returned the expected failure. Normal application and service checks passed, then the lab services stopped gracefully with data retained. |
| Workflow and repository checks | Data, backend and frontend regressions ran locally as above. Actionlint, source compilation and Git whitespace/publish policy checks were run. Hosted Actions, the full official-data backfill and Pages publishing were outside this local run. Cron jobs were supplied for manual installation. |

Grafana's restart panel reports changes in observed process start timestamps. Exact restart counts for the current containers come from Docker in the status script. The Node Exporter on Docker Desktop measures Linux engine resources. No new historical release numbers were generated by fixture tests.

The live high-disk rule also fired on three Docker Desktop mount aliases for the same Windows C: drive. The native Windows check confirmed 96.37% used and 14.35 GiB free on 16 December. The disposable disk drill ran on a separate tmpfs.

The first live integration attempts exposed Airflow standalone's partial recovery after losing PostgreSQL and a stalled local HTTP request during the outage. The final integration explicitly restored Airflow after PostgreSQL came back when its component status failed to recover. Both the baseline and the new operations coverage used the separate fixture project and its own PostgreSQL volume.

## Resume bullets

- Instrumented a Docker Compose data platform with Prometheus, Spring Boot Actuator and three provisioned Grafana dashboards for Linux, application and Airflow monitoring.
- Built and tested Linux Bash tooling for resource and service health, exit-coded diagnostics, timestamped reports and log rotation.
- Exercised controlled service outages and verified a PostgreSQL archive by restoring it into a network-isolated container and querying the restored warehouse.

See [30 implementation-based interview questions](interview-preparation.md) and [optional recommendations](additional-improvements.md).

## Modified files

- `.dockerignore`
- `.env.example`
- `.github/workflows/ci.yml`
- `.gitignore`
- `README.md`
- `airflow/Dockerfile`
- `airflow/dags/nyc_taxi_monthly_etl.py`
- `airflow/tests/test_dag.py`
- `backend/pom.xml`
- `backend/src/main/java/com/trippulse/api/config/RequestLoggingFilter.java`
- `backend/src/main/resources/application.yml`
- `docker-compose.yml`
- `docs/runbooks/operations.md`
- `frontend/Dockerfile`
- `scripts/check_tracked_files.py`
- `scripts/init_env.py`

## New files

- `.github/workflows/operations.yml`
- `airflow/bootstrap_standalone.py`
- `docs/incidents/INC-001-postgres-unavailable.md`
- `docs/incidents/INC-002-api-unavailable.md`
- `docs/incidents/INC-003-airflow-task-failure.md`
- `docs/incidents/INC-004-disk-pressure.md`
- `docs/incidents/INC-005-restart-and-persistence.md`
- `docs/operations/additional-improvements.md`
- `docs/operations/alerting-guide.md`
- `docs/operations/architecture.md`
- `docs/operations/backup-and-recovery.md`
- `docs/operations/bash-scripts.md`
- `docs/operations/docker-operations.md`
- `docs/operations/grafana-dashboards.md`
- `docs/operations/implementation-report.md`
- `docs/operations/incident-response.md`
- `docs/operations/installation.md`
- `docs/operations/interview-preparation.md`
- `docs/operations/linux-administration.md`
- `docs/operations/maintenance-runbook.md`
- `docs/operations/monitoring-guide.md`
- `docs/operations/repository-audit.md`
- `docs/operations/troubleshooting.md`
- `monitoring/airflow_exporter.py`
- `monitoring/alertmanager.yml`
- `monitoring/blackbox.yml`
- `monitoring/grafana/dashboards/application.json`
- `monitoring/grafana/dashboards/infrastructure.json`
- `monitoring/grafana/dashboards/pipeline.json`
- `monitoring/grafana/provisioning/dashboards/trippulse.yml`
- `monitoring/grafana/provisioning/datasources/prometheus.yml`
- `monitoring/prometheus/alerts.test.yml`
- `monitoring/prometheus/alerts.yml`
- `monitoring/prometheus/prometheus.yml`
- `ops/cron/trippulse.cron`
- `ops/logrotate/trippulse.conf`
- `scripts/monitoring/application_health_check.sh`
- `scripts/monitoring/disk_monitor.sh`
- `scripts/monitoring/generate_health_report.sh`
- `scripts/monitoring/service_health_check.sh`
- `scripts/monitoring/system_health_check.sh`
- `scripts/operations/backup_postgres.sh`
- `scripts/operations/common.sh`
- `scripts/operations/platform_status.sh`
- `scripts/operations/restart_service.sh`
- `scripts/operations/start_platform.sh`
- `scripts/operations/stop_platform.sh`
- `scripts/operations/verify_backup.sh`
- `tests/operations/airflow_drill.sh`
- `tests/operations/health_test.sh`
- `tests/operations/integration.sh`
- `tests/operations/verify_grafana.py`

No removals.
