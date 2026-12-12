# TripPulse design

TripPulse gives recruiters a reproducible view of dispatch demand in a six-month Yellow Taxi sample. The dashboard reads a validated static release produced by the same warehouse and Java API used locally. GitHub Pages serves the frontend and the recorded API demonstration. Docker Compose runs the private data platform.

The requested hosting model makes static aggregate publication the default. A Java service remains available locally and during CI to serve, validate, and record data. The sample is exactly 200,000 original file rows per month. Validation then accounts for rejects and duplicate candidates explicitly. Persistent source checksums identify a batch version and the warehouse enforces fingerprint uniqueness. TLC wall-clock timestamps are used for demand groupings.

The warehouse uses PostgreSQL date, time, zone, payment and vendor dimensions, a deduplicated trip fact, staging, and an audit trail. Airflow owns the monthly schedule and historical executions. The browser filters grouped pickup demand at month, pickup zone, day, hour and payment-type grain. Downloads and tables use safe aggregate records. Full runs verify and record results before any release.

## Interfaces

- The warehouse and API use UTC for run metadata and local NYC wall time for trip times. A trip has `id`, `pickup_at`, `dropoff_at`, `pickup_zone_id`, `dropoff_zone_id`, `passenger_count`, `distance_miles`, `fare_amount`, `total_amount`, `duration_seconds`, and `payment_type_id`. The authoritative migration is under `database/migrations`.
- Supported integration entry points are `python -m etl` and the DAG `nyc_taxi_monthly_etl`, PostgreSQL through `TRIPPULSE_DSN`, and Java HTTP under `/api/v1`.
- The dashboard export has `generatedAt`, `repository`, `workflowUrl`, `summary`, `zones`, `payments`, `cube`, `batches`, `quality`, `executionHistory`, `rerun`, `api`, `sql`, and `testing`. The compact cube rows have month string, pickup zone integer, ISO weekday integer, pickup hour integer, payment code integer, count, distance sum, duration seconds sum, fare sum, and total sum.
- Release data comes from the pipeline. The frontend can render an explicit unavailable state for a fresh checkout. Browser test fixtures are kept outside deployed assets.
