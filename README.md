# TripPulse · NYC Taxi Demand Analytics

TripPulse is Sundaram Pandey's data engineering and analytics portfolio project. It answers **when and where Yellow Taxi pickups concentrate**, with the data quality evidence beside the demand analysis. Operations teams can use those patterns to investigate staffing windows, airport flows and pickup coverage.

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

[Desktop screenshot](https://sundaram04.github.io/trippulse-data-engineering/data/evidence/dashboard-desktop.png) · [Mobile screenshot](https://sundaram04.github.io/trippulse-data-engineering/data/evidence/dashboard-mobile.png)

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

## Verification and performance

Every monthly batch reconciles input to accepted unique facts, rejected records and duplicate records. The full workflow runs both six-month Airflow backfills against one warehouse and compares ordered fact and analytics hashes before and after. It records each execution including reruns that insert zero rows. The workflow compares the exported aggregates with the live API and runs browser checks before the Pages deployment.

PostgreSQL performance evidence records repeated `EXPLAIN (ANALYZE, BUFFERS)` measurements on the same data and query with and without the tested index. Use the actual execution plans and environment when interpreting timing. [Performance evidence](reports/performance/README.md)

[Data quality](reports/data-quality/README.md) · [Reconciliation](reports/reconciliation/README.md) · [Testing and coverage](reports/testing/README.md) · [GitHub Actions executions](https://github.com/Sundaram04/trippulse-data-engineering/actions)

## Engineering choices

- PyArrow reads Parquet metadata and batches, Pandas loads the zone lookup, and PySpark applies typed validation, fingerprints and deduplication.
- PostgreSQL stores constrained facts, conformed dimensions, per-execution audit history and reusable analytics.
- Spring Boot exposes a read-only Spring Data JPA API, documented by OpenAPI and checked with JUnit, Mockito, MockMvc and Testcontainers.
- React, TypeScript, Vite, Tailwind and ECharts render a browser-only snapshot. Playwright covers navigation, filters, charts and desktop/mobile layout.
- GitHub Actions separates fixture CI, quality checks, backend integration, frontend tests, the full backfill and Pages deployment. The scheduled workflow rebuilds the published historical scope and refreshes evidence.

A production expansion could add sample weights or use complete files, add automated alerts to a monitoring platform, and revisit warehouse partitioning as the time span grows.

Code is [MIT licensed](LICENSE). The public trip data and boundaries are attributed to the NYC Taxi and Limousine Commission and NYC Open Data.
