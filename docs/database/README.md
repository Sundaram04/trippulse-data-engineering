# Warehouse model and data dictionary

~~~mermaid
erDiagram
    DIM_DATE ||--o{ FACT_TRIPS : pickup_day
    DIM_TIME ||--o{ FACT_TRIPS : pickup_hour
    DIM_TAXI_ZONE ||--o{ FACT_TRIPS : pickup_zone
    DIM_TAXI_ZONE ||--o{ FACT_TRIPS : dropoff_zone
    DIM_PAYMENT_TYPE ||--o{ FACT_TRIPS : payment_code
    DIM_VENDOR ||--o{ FACT_TRIPS : vendor_code
    ETL_BATCH_RUNS ||--o{ STAGING_TRIPS : run_key
    ETL_BATCH_RUNS ||--o{ ETL_REJECTED_RECORDS : run_id
    ETL_BATCH_RUNS ||--o{ ETL_DATA_QUALITY_METRICS : run_id
    BATCH_SOURCES ||..o{ ETL_BATCH_RUNS : batch_month_and_fingerprint
~~~

- **staging.staging_trips** has one row per execution and original file row offset. It holds typed fields, rejection code or deduplication rank, and fingerprint.
- **warehouse.fact_trips** has one accepted unique trip candidate per globally unique SHA-256 fingerprint. Its generated bigint ID is used by the local API. Pickup and drop-off use the NYC wall-clock timestamps supplied by TLC. Duration is in seconds, distance is in miles to three decimal places, and fare and total are recorded dollars to cents. Passenger count is nullable.
- **warehouse.dim_date** derives year, month, ISO weekday and weekend from the date key. **dim_time** enumerates the 24 pickup hours.
- **warehouse.dim_taxi_zone** maps official location IDs to names, boroughs and service zones. It serves pickup and drop-off.
- **warehouse.dim_payment_type** and **dim_vendor** store TLC codes and labels.
- **audit.batch_sources** pins one dataset signature per batch month. It stores source, lookup and sample checksums, row counts and the sampling method.
- **audit.etl_batch_runs** records execution status, counts, timestamps, duration and source evidence. Successful runs must reconcile at the database constraint.
- **audit.etl_rejected_records** records one primary reason and original payload per rejected source row per execution. Access is private.
- **audit.etl_data_quality_metrics** stores named non-negative counts keyed by run.
- **analytics** contains views and an hourly pickup-zone materialized view.

Primary and foreign keys and range constraints enforce the warehouse contract. The unique fingerprint provides global duplicate prevention. Composite indexes help common date/zone and paginated queries. The requested six-month sample uses a single fact table. Partitioning by month would complicate global fingerprint uniqueness at this scale. Revisit the trade-off when data volume or retention makes partition pruning useful.

[Migrations](../../database/migrations) · [Analytical SQL](../../database/queries/demand.sql)
