# PostgreSQL warehouse

Apply both ordered migration files with `python -m etl migrate`. The runner records SHA-256 for each migration in `public.trippulse_migrations`. Deploy new changes as a new migration.

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_TRIPS : pickup_date
    DIM_TIME ||--o{ FACT_TRIPS : pickup_hour
    DIM_TAXI_ZONE ||--o{ FACT_TRIPS : pickup_zone_id
    DIM_TAXI_ZONE ||--o{ FACT_TRIPS : dropoff_zone_id
    DIM_PAYMENT_TYPE ||--o{ FACT_TRIPS : payment_type_id
    DIM_VENDOR ||--o{ FACT_TRIPS : vendor_id
    ETL_BATCH_RUNS ||--o{ STAGING_TRIPS : run_key
    ETL_BATCH_RUNS ||--o{ ETL_REJECTED_RECORDS : run_id
    ETL_BATCH_RUNS ||--o{ ETL_DATA_QUALITY_METRICS : run_id
    BATCH_SOURCES ||--o{ ETL_BATCH_RUNS : batch_month
    FACT_TRIPS }o..o{ HOURLY_ZONE_DEMAND : aggregate
    FACT_TRIPS }o..o{ PICKUP_DEMAND_CUBE : aggregate
```

The source-to-run relationship is logical. A run can fail before source metadata is available. Views aggregate facts and do not store foreign keys.

## Data dictionary

- **`staging.staging_trips`** holds one classified input row identified by `(run_key, source_row)`. `source_row` is the zero-based original Parquet row position. Valid rows carry a fingerprint and first-occurrence rank. Rejected rows carry their primary reason and source payload. A successful transaction clears its own staging rows. A failure leaves staging available for investigation and retry.
- **`warehouse.fact_trips`** holds one accepted unique trip. `id` is the API’s surrogate key and `fingerprint` is the globally unique deterministic duplicate key. `batch_month` is the first day of the source batch month. Pickup and drop-off timestamps are NYC wall time; `pickup_date`, `pickup_hour` and `duration_seconds` are checked against those values. Zone, vendor and payment identifiers reference dimensions. Passenger count can be null. Distance is in miles and fare and total are in recorded USD.
- **`warehouse.dim_date`** contains observed pickup dates, calendar month, year, ISO weekday and weekend status. **`warehouse.dim_time`** contains 24 local clock hours.
- **`warehouse.dim_taxi_zone`** contains the TLC zone key, zone name, borough and geographical service label. **`warehouse.dim_payment_type`** and **`warehouse.dim_vendor`** map TLC integer keys to labels.
- **`audit.batch_sources`** binds each successful month to its source, zone lookup and selected row hashes, methodology and row counts. A changed signature requires a separate warehouse or an explicit data migration.
- **`audit.etl_batch_runs`** tracks each execution separately. It records the bound month, run ID, start and end in UTC, source and sample identity, duration, and exclusive input, accepted, rejected and duplicate counts. `inserted_count` measures physical new fact rows. A repeat execution uses a different run key and retains the original row classification.
- **`audit.etl_rejected_records`** contains one rejected source row and its primary rejection reason for each audit run. **`audit.etl_data_quality_metrics`** stores named integer measurements, including rejection reason counts, optional-null candidates, duplicate classification and inserts.
- **`analytics.hourly_zone_demand`** is materialized at month, pickup date, pickup zone and hour grain. **`analytics.pickup_demand_cube`** uses month, pickup zone, ISO weekday, hour and payment code grain. Its distance, duration, fare, and total sums support weighted summaries. **`analytics.monthly_demand`** and **`analytics.latest_successful_batch`** expose monthly metrics and the latest reconciled execution.

## Query analysis

`database/queries/demand.sql` runs the study queries in PostgreSQL. Calculations describe the sampled, accepted records. Use `database/queries/reconciliation.sql` to compare latest execution counts with the facts and materialized view. Zero-distance trips, TLC unknown and outside-NYC zones, and signed fare adjustments remain visible where they meet the documented quality rules.

`python -m etl benchmark --samples 5 --output .runtime/performance.json` records real PostgreSQL execution plans, buffer activity and median execution times for a zone-and-month lookup. It compares warmed runs before and after a rollback-isolated index drop and verifies equivalent query results. Run the benchmark against a disposable full warehouse because the transactional index drop locks the fact table during the baseline measurements.

The fact table uses a global fingerprint constraint. A composite month, pickup zone and pickup time index supports selective reads. A pickup time and ID index supports pagination, and a drop-off zone index supports reverse lookups. Partitioning would require additional machinery to enforce global uniqueness in PostgreSQL; the sampled data volume does not justify that cost.
