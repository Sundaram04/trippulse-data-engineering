# Repository audit and implementation plan

Baseline reviewed on 16 December 2026 at `283acad`. The checkout was clean. The existing Compose project had stopped runtime containers, a completed migration, and a named PostgreSQL volume. Use a separate Compose project, runtime directory and ports for failure drills.

## Architecture and gaps

| Area | Existing capability | Operational gap |
| --- | --- | --- |
| Ingestion and warehouse | PyArrow extracts pinned TLC Parquet, Spark validates and transforms, PostgreSQL 17 stores staging, facts, analytics and audit data. Migrations and backfill reconcile accepted/rejected counts and verify idempotency. | Batch evidence exists after execution. Live availability, job state and alerts need independent monitoring. |
| Compose | PostgreSQL, one-shot migration, Airflow 3.4.1 standalone with LocalExecutor, Spring Boot 4.1.3 and an Nginx-hosted React snapshot. Ports are loopback-bound. | PostgreSQL checks accepting connections. Airflow checks HTTP alone. API and frontend lack Compose health checks. Restart policy, resource controls and log retention are absent. |
| Backend | Java 21 target, read-only warehouse role, structured ECS logging, route/status/duration logging, readiness API, and Actuator health. | No Prometheus registry, latency histograms or separately scoped metrics port. |
| Airflow | Serial 15-stage DAG, bounded retries, fixture mode, warehouse failure audit and local task logs. | Scheduler health and retained task and DAG state are not visible to Prometheus. Container-local task logs are lost on recreation. |
| Frontend and deployment | React/Vite reads static snapshot JSON. Pages builds from a validated successful release artifact. | Pages needs no local monitoring integration. Local frontend should have HTTP health. |
| Existing tooling | `init_env.py`, migration scripts, native backfill verifier, fixture test harness, release exporter/validator and evidence tooling. | Host diagnostics, graceful stop/restart workflows, backup verification, cron and incident procedures are missing. |
| Existing CI | Python/Airflow fixture warehouse, Java/Testcontainers, frontend coverage and Playwright, tracked-file checks, scheduled full ETL, separate Pages publishing. | Add a disposable operations test job with no role in publishing. Preserve existing release evidence and workflows. |

## PhonePe Platform Engineer 1 alignment

| Responsibility | Baseline and project evidence | Scope |
| --- | --- | --- |
| System monitoring and alert triage | Warehouse audit and API health. Add independent probes, exporter signals, dashboards, actionable alert rules and synthetic failure exercises. | Mandatory |
| Linux daily operations and automation | Compose and ETL scripts. Add Bash resource checks, Docker status, cron, logrotate and timestamped reports. | Mandatory |
| Patching and routine maintenance | Several images already pin exact releases or digests. Document maintenance checks and recovery procedures. Rehearse controlled host and image patching separately. | Basic runbook mandatory, patch rehearsal proposed |
| Windows and Linux administration | Windows is the development host and Docker trusts a Linux engine. Linux checks cover the engine host or the shell environment where they run. | Windows diagnostics proposed |
| Access, Active Directory, DNS and DHCP | PostgreSQL reader role and Compose DNS are present. This environment has no directory domain or DHCP lab. | Layered DNS diagnostics proposed, directory and DHCP practice remain separate |
| Incident handling, knowledge base and SOPs | Existing ETL troubleshooting guide. Add five reproducible drills, alerts, runbooks and safe restore verification. | Mandatory |

Source [PhonePe Platform Engineer 1 posting](https://jobs.smartrecruiters.com/phonepelimited/1000000000006393).

## Implementation order

| Phase | Files and approach | Tests and risks |
| --- | --- | --- |
| Core monitoring | `docker-compose.yml`, backend Maven and YAML, `monitoring/`. Add a monitoring profile, internal Actuator port, Node Exporter, PostgreSQL exporter, HTTP probes and bounded Airflow metadata exporter. Provision Grafana and keep the existing database mount. | Build images and verify scrape queries. Airflow 3.4 health needs JSON component validation. Its metadata schema is version-specific. Docker Desktop node metrics describe its Linux engine. |
| Host operations | `scripts/monitoring/`, `scripts/operations/`, `ops/`. Add health scripts, private logs, cron/logrotate templates and graceful lifecycle commands. | Mock edge cases in Bash, run Linux checks and test from a clean environment. Cron requires a working Docker context and permissions. |
| Reliability, alerting and recovery | Compose resource and restart settings, Prometheus rules, local Alertmanager, PostgreSQL logical archive plus isolated restore. | Test each alert expression, Docker recovery and persistent data. Keep restore off the live stack. Resource caps need headroom for Spark. |
| Incident validation | `docs/incidents/`, `tests/operations/` and CI. Use fixture-only isolated stacks for outages and bounded disk exercises. | Check alert entry and recovery, logs, data after restart, and controlled task clear. |
| Regression and documentation | README, `docs/operations/`, implementation report and interview notes. | Re-run available baseline suites and report observed outcomes. No production or release volume should receive drill writes. |
