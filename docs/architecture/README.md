# Architecture

~~~mermaid
flowchart LR
  T[Official TLC Parquet and zone lookup] --> E[Extract, verify and sample]
  E --> S[PySpark clean, validate and fingerprint]
  S --> W[PostgreSQL staging, dimensions and facts]
  W --> A[Materialized analytics and audit]
  A --> J[Spring Boot API]
  J --> V[Validated API capture]
  W --> V
  V --> R[React analytics]
  R --> P[GitHub Pages]
  AF[Airflow monthly orchestration] -. schedules and retries .-> E
  AF -. schedules and retries .-> S
  AF -. schedules and retries .-> W
  AF -. schedules and retries .-> A
  GH[GitHub Actions] -. verifies and packages .-> V
  GH -. publishes .-> P
~~~

Airflow separates work by month and execution ID. Shared temporary storage carries validated files between tasks. PostgreSQL is the durable source for facts and audits. A successful run has independently checkable source, sample, fact and analytics hashes. The backend uses a role with read-only transactions and grants limited to analytics, warehouse and two audit relations.

The browser uses an aggregate cube at the grain of batch month, pickup zone, ISO weekday, pickup hour and payment code. Each cell contains trip count and additive distance, duration, base fare and total amount. The dashboard sums those cells after filtering and divides by count once for averages. Zone and payment dimensions provide the display labels. The public release includes endpoint contracts and captures aggregate responses. The local API additionally serves paginated trip records.

GitHub Actions executes and validates the initial historical backfill and an independent rerun. Frontend builds can reuse a validated artifact while it is retained. A scheduled refresh regenerates the artifact from the same official scope.
