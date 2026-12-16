# TripPulse · NYC Taxi Demand Analytics

TripPulse is Sundaram Pandey's data engineering and analytics portfolio project. It answers **when and where Yellow Taxi pickups concentrate**, with the data quality evidence beside the demand analysis. Operations teams can use those patterns to investigate staffing windows, airport flows and pickup coverage.

A local operations profile adds live infrastructure, API and pipeline monitoring, Linux health checks, alerting and an isolated PostgreSQL restore exercise.

[![Continuous integration](https://github.com/Sundaram04/trippulse-data-engineering/actions/workflows/ci.yml/badge.svg)](https://github.com/Sundaram04/trippulse-data-engineering/actions/workflows/ci.yml)
[![Historical backfill](https://github.com/Sundaram04/trippulse-data-engineering/actions/workflows/full-etl.yml/badge.svg)](https://github.com/Sundaram04/trippulse-data-engineering/actions/workflows/full-etl.yml)
[![GitHub Pages deployment](https://github.com/Sundaram04/trippulse-data-engineering/actions/workflows/pages.yml/badge.svg)](https://github.com/Sundaram04/trippulse-data-engineering/actions/workflows/pages.yml)

[Dashboard](https://sundaram04.github.io/trippulse-data-engineering/) · [Full workflow and measured reports](https://github.com/Sundaram04/trippulse-data-engineering/actions/workflows/full-etl.yml) · [Runbook](docs/runbooks/operations.md) · [Interview preparation](INTERVIEW_PREPARATION.md)

## What the dashboard measures

TripPulse samples 200,000 input rows from each January–June 2024 Yellow Taxi Parquet file. Monthly acceptance counts, peaks and fare totals describe those samples. Equal monthly sample sizes support comparison of within-sample patterns. They do not estimate citywide trip totals or unadjusted volume growth. Fare is the recorded base fare unless explicitly labeled total amount. Pickup hours use the NYC wall-clock timestamps supplied by TLC.

- **Executive dashboard** shows rejection and duplicate accounting, trip metrics, demand shape, payment split and the pickup map.
- **Demand analytics** filters the same additive aggregates by month, borough, zone, weekday and hour. Weighted averages use the matching trip count.
- **Pipeline and quality** show the actual backfill, rerun evidence, validation outcomes and rejection reasons.
- **SQL and API** show executed queries and recorded aggregate API responses with their OpenAPI schemas. Local Swagger connects to the running service.

[NYC TLC trip data and zone lookup](https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page) · [Official NYC Taxi Zone polygons](https://data.cityofnewyork.us/Transportation/NYC-Taxi-Zones/8meu-9t5y)

The pickup map groups the official shared outlines for Corona (56/57) and the harbor islands (103/104/105). Filters and zone rankings retain their individual TLC location IDs.

## Dashboard previews

![TripPulse executive dashboard with the validated TLC snapshot](https://sundaram04.github.io/trippulse-data-engineering/data/evidence/dashboard-desktop.png)

[Mobile screenshot](https://sundaram04.github.io/trippulse-data-engineering/data/evidence/dashboard-mobile.png)

## Architecture

~~~mermaid
flowchart LR
  TLC[NYC TLC data] --> EX[Python and PyArrow extraction]
  EX --> SP[PySpark validation and transformation]
  SP --> PG[PostgreSQL staging, warehouse and audit]
  PG --> API[Java 21 and Spring Boot REST API]
  PG --> SNAP[Validated aggregate snapshot]
  API --> SNAP
  SNAP --> REACT[React and ECharts dashboard]
  REACT --> PAGES[GitHub Pages]
  AF[Apache Airflow monthly DAG and backfills] -. Orchestrates .-> EX
  AF -. Orchestrates .-> SP
  AF -. Orchestrates .-> PG
  CI[GitHub Actions] -. Executes checks and deploys .-> PAGES
  API -. Actuator metrics .-> PROM[Prometheus]
  PG -. PostgreSQL exporter .-> PROM
  AF -. Airflow health and metadata .-> PROM
  HOST[Linux host and service probes] -. Exporters .-> PROM
  PROM --> GRAF[Grafana dashboards]
  PROM --> ALERT[Local Alertmanager]
~~~

The Compose deployment serves PostgreSQL, Airflow, the Java API and the dashboard on loopback. GitHub Actions runs temporary services and publishes only the validated snapshot and site assets. Hosted pages have no connection to a live Java process.

[Architecture notes](docs/architecture/README.md) · [Warehouse ER diagram and dictionary](docs/database/README.md) · [Airflow DAG](airflow/dags/nyc_taxi_monthly_etl.py) · [Advanced SQL](database/queries/demand.sql) · [Backend API](docs/api/README.md)

## Run locally

Prerequisites are Docker with Compose and Python 3.11 or newer on the host. Containers provide Airflow, Spark and Java. Start from a fresh checkout.

~~~bash
python scripts/init_env.py --historical-only
docker compose up -d --build --wait postgres airflow backend
docker compose exec -T airflow python scripts/backfill.py --output /opt/trippulse/work/reconciliation.json
~~~

- Airflow UI is [localhost:8088](http://localhost:8088). Read the generated Airflow admin password from the local Airflow password file using the runbook.
- API health is [localhost:8080/api/v1/health](http://localhost:8080/api/v1/health). Interactive OpenAPI is [localhost:8080/swagger-ui.html](http://localhost:8080/swagger-ui.html).
- Start the dashboard with `docker compose up -d --build frontend`. Copy a validated release artifact into `frontend/public/data` before building to explore the measured snapshot locally.
- The full [runbook](docs/runbooks/operations.md) covers single-month runs, tests, recovery, performance measurements, snapshot export and redeployment.

## Operate and monitor TripPulse

For a fresh checkout, generate .env as above. For an existing checkout without a Grafana credential, run `python scripts/init_env.py --add-monitoring` once. Start the full profile from Linux, WSL or PowerShell.

~~~bash
docker compose --profile monitoring up -d --build --wait --wait-timeout 240
~~~

Open [Prometheus Targets](http://localhost:9090/targets), [Grafana](http://localhost:3000) or [Alertmanager](http://localhost:9093). Sign into Grafana as `admin` with its local setup password and open the **TripPulse Operations** folder.

- [Install and configure](docs/operations/installation.md) · [Architecture](docs/operations/architecture.md) · [Metric reference](docs/operations/monitoring-guide.md)
- [Linux schedules and log rotation](docs/operations/linux-administration.md) · [Bash commands](docs/operations/bash-scripts.md) · [Docker operations](docs/operations/docker-operations.md)
- [Dashboards](docs/operations/grafana-dashboards.md) · [Alerts](docs/operations/alerting-guide.md) · [Incident drills](docs/operations/incident-response.md) · [Backups](docs/operations/backup-and-recovery.md)
- [Troubleshooting](docs/operations/troubleshooting.md) · [Maintenance](docs/operations/maintenance-runbook.md) · [Interview practice](docs/operations/interview-preparation.md)
- [Implementation and verification report](docs/operations/implementation-report.md) · [Repository audit and PhonePe role mapping](docs/operations/repository-audit.md) · [Approval-only proposals](docs/operations/additional-improvements.md)

**Screenshot checklist** for a local demonstration

- Prometheus Targets with real scrapes, plus an API readiness query.
- Grafana infrastructure, application and pipeline dashboards after API traffic and a completed fixture DAG.
- Alertmanager during the isolated API outage, followed by its resolution.
- Linux health report and successful isolated archive restore with local identifiers and paths redacted.

## Measured release

The January–June 2024 Airflow backfill processed **1,200,000 input rows**. It accepted **1,196,128 unique trips (99.68%)**, rejected **3,872 rows**, and classified **0 rows as duplicates**. The 18:00 NYC pickup hour was busiest with **85,776 trips**. Midtown Center led pickup zones with **56,418 trips**.

- **Airflow and idempotency.** The initial backfill took 393.429 seconds. The rerun took 343.543 seconds and inserted zero rows. All 12 audit executions reconciled, all 180 task instances succeeded, and the fact and analytics SHA-256 checksums matched. Both passes and the independent verification took 775.405 seconds. [Successful full run](https://github.com/Sundaram04/trippulse-data-engineering/actions/runs/49080345736) · [Reconciliation evidence](https://sundaram04.github.io/trippulse-data-engineering/data/evidence/reconciliation.json)
- **SQL performance.** The January JFK hourly query produced the same result in both variants. Five warm-cache runs measured a median of 3.478 ms with the composite index and 55.794 ms without it on PostgreSQL 17.9. [Execution plans and measurements](https://sundaram04.github.io/trippulse-data-engineering/data/evidence/performance.json)
- **Testing.** The release passed 24 Python and Airflow tests, 26 Java tests, and five Playwright browser tests. ETL application line coverage was 89.43% and Java coverage was 96.72%. The release validated the live API against the warehouse and browser-tested the measured snapshot at desktop and mobile sizes. [Test reports](https://github.com/Sundaram04/trippulse-data-engineering/actions/runs/49080345736/artifacts/16662293523)

[Data quality](reports/data-quality/README.md) · [Reconciliation](reports/reconciliation/README.md) · [Testing and coverage](reports/testing/README.md) · [Full dataset manifest](https://sundaram04.github.io/trippulse-data-engineering/data/evidence/manifests.json) · [GitHub Actions executions](https://github.com/Sundaram04/trippulse-data-engineering/actions)

## Engineering choices

- PyArrow reads Parquet metadata and batches, Pandas loads the zone lookup, and PySpark applies typed validation, fingerprints and deduplication.
- PostgreSQL stores constrained facts, conformed dimensions, per-execution audit history and reusable analytics.
- Spring Boot exposes a read-only Spring Data JPA API, documented by OpenAPI and checked with JUnit, Mockito, MockMvc and Testcontainers.
- React, TypeScript, Vite, Tailwind and ECharts render a browser-only snapshot. Playwright covers navigation, filters, charts and desktop/mobile layout.
- GitHub Actions separates fixture CI, quality checks, backend integration, frontend tests, the full backfill and Pages deployment. The scheduled workflow rebuilds the published historical scope and refreshes evidence.

A data expansion could add sample weights or use complete files and revisit warehouse partitioning as the time span grows.

Code is [MIT licensed](LICENSE). The public trip data and boundaries are attributed to the NYC Taxi and Limousine Commission and NYC Open Data.
