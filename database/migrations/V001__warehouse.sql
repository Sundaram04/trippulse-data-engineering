CREATE SCHEMA staging;
CREATE SCHEMA warehouse;
CREATE SCHEMA analytics;
CREATE SCHEMA audit;

CREATE TABLE warehouse.dim_date (
    day date PRIMARY KEY,
    year smallint GENERATED ALWAYS AS (extract(year FROM day)::smallint) STORED,
    month smallint GENERATED ALWAYS AS (extract(month FROM day)::smallint) STORED,
    iso_weekday smallint GENERATED ALWAYS AS (extract(isodow FROM day)::smallint) STORED,
    is_weekend boolean GENERATED ALWAYS AS (extract(isodow FROM day) >= 6) STORED
);

CREATE TABLE warehouse.dim_time (
    hour smallint PRIMARY KEY CHECK (hour BETWEEN 0 AND 23)
);
INSERT INTO warehouse.dim_time SELECT generate_series(0, 23);

CREATE TABLE warehouse.dim_taxi_zone (
    id smallint PRIMARY KEY CHECK (id > 0),
    name text NOT NULL CHECK (name <> ''),
    borough text NOT NULL CHECK (borough <> ''),
    service_zone text NOT NULL DEFAULT 'Unknown'
);

CREATE TABLE warehouse.dim_payment_type (
    id smallint PRIMARY KEY CHECK (id BETWEEN 0 AND 6),
    name text NOT NULL UNIQUE
);
INSERT INTO warehouse.dim_payment_type VALUES
    (0, 'Flex Fare'), (1, 'Credit card'), (2, 'Cash'), (3, 'No charge'), (4, 'Dispute'),
    (5, 'Unknown'), (6, 'Voided trip');

CREATE TABLE warehouse.dim_vendor (
    id smallint PRIMARY KEY CHECK (id > 0),
    name text NOT NULL UNIQUE
);
INSERT INTO warehouse.dim_vendor VALUES
    (1, 'Creative Mobile Technologies'), (2, 'VeriFone'), (6, 'Myle'), (7, 'Helix');

CREATE TABLE audit.etl_batch_runs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_key text NOT NULL UNIQUE CHECK (run_key <> ''),
    batch_month date NOT NULL CHECK (extract(day FROM batch_month) = 1),
    status text NOT NULL CHECK (status IN ('RUNNING', 'SUCCEEDED', 'FAILED')),
    input_count bigint NOT NULL DEFAULT 0 CHECK (input_count >= 0),
    accepted_count bigint NOT NULL DEFAULT 0 CHECK (accepted_count >= 0),
    rejected_count bigint NOT NULL DEFAULT 0 CHECK (rejected_count >= 0),
    duplicate_count bigint NOT NULL DEFAULT 0 CHECK (duplicate_count >= 0),
    inserted_count bigint NOT NULL DEFAULT 0 CHECK (inserted_count BETWEEN 0 AND accepted_count),
    source_url text,
    source_filename text,
    source_sha256 text CHECK (source_sha256 ~ '^[a-f0-9]{64}$'),
    source_row_count bigint CHECK (source_row_count >= input_count),
    sample_sha256 text CHECK (sample_sha256 ~ '^[a-f0-9]{64}$'),
    dataset_fingerprint text CHECK (dataset_fingerprint ~ '^[a-f0-9]{64}$'),
    started_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    finished_at timestamptz,
    duration_seconds numeric(14,3) CHECK (duration_seconds >= 0),
    error_message text,
    CHECK (status <> 'SUCCEEDED' OR (
        input_count = accepted_count + rejected_count + duplicate_count AND input_count > 0
        AND dataset_fingerprint IS NOT NULL AND source_sha256 IS NOT NULL
        AND sample_sha256 IS NOT NULL AND source_row_count IS NOT NULL
        AND finished_at IS NOT NULL AND duration_seconds IS NOT NULL
    )),
    CHECK (finished_at >= started_at)
);

CREATE TABLE audit.batch_sources (
    batch_month date PRIMARY KEY CHECK (extract(day FROM batch_month) = 1),
    dataset_fingerprint text NOT NULL CHECK (dataset_fingerprint ~ '^[a-f0-9]{64}$'),
    source_sha256 text NOT NULL CHECK (source_sha256 ~ '^[a-f0-9]{64}$'),
    zone_sha256 text NOT NULL CHECK (zone_sha256 ~ '^[a-f0-9]{64}$'),
    sample_sha256 text NOT NULL CHECK (sample_sha256 ~ '^[a-f0-9]{64}$'),
    source_row_count bigint NOT NULL CHECK (source_row_count > 0),
    sample_row_count bigint NOT NULL CHECK (sample_row_count BETWEEN 1 AND source_row_count),
    sampling_method text NOT NULL
);

CREATE TABLE staging.staging_trips (
    run_key text NOT NULL REFERENCES audit.etl_batch_runs(run_key) ON DELETE CASCADE,
    source_row bigint NOT NULL CHECK (source_row >= 0),
    reject_reason text,
    record jsonb,
    fingerprint text,
    dedup_rank integer,
    pickup_at timestamp,
    dropoff_at timestamp,
    pickup_zone_id smallint,
    dropoff_zone_id smallint,
    passenger_count smallint,
    distance_miles numeric(10,3),
    fare_amount numeric(12,2),
    total_amount numeric(12,2),
    duration_seconds integer,
    payment_type_id smallint,
    vendor_id smallint,
    PRIMARY KEY (run_key, source_row),
    CHECK (reject_reason IS NOT NULL OR (fingerprint IS NOT NULL AND dedup_rank > 0))
);

CREATE TABLE warehouse.fact_trips (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    fingerprint text NOT NULL UNIQUE CHECK (fingerprint ~ '^[a-f0-9]{64}$'),
    batch_month date NOT NULL CHECK (extract(day FROM batch_month) = 1),
    pickup_at timestamp NOT NULL,
    dropoff_at timestamp NOT NULL CHECK (dropoff_at > pickup_at),
    pickup_date date NOT NULL REFERENCES warehouse.dim_date(day),
    pickup_hour smallint NOT NULL REFERENCES warehouse.dim_time(hour),
    pickup_zone_id smallint NOT NULL REFERENCES warehouse.dim_taxi_zone(id),
    dropoff_zone_id smallint NOT NULL REFERENCES warehouse.dim_taxi_zone(id),
    passenger_count smallint CHECK (passenger_count BETWEEN 0 AND 9),
    distance_miles numeric(10,3) NOT NULL CHECK (distance_miles BETWEEN 0 AND 500),
    fare_amount numeric(12,2) NOT NULL CHECK (fare_amount BETWEEN -10000 AND 10000),
    total_amount numeric(12,2) NOT NULL CHECK (total_amount BETWEEN -10000 AND 10000),
    duration_seconds integer NOT NULL CHECK (duration_seconds BETWEEN 1 AND 86400),
    payment_type_id smallint NOT NULL REFERENCES warehouse.dim_payment_type(id),
    vendor_id smallint NOT NULL REFERENCES warehouse.dim_vendor(id),
    CHECK (fare_amount * total_amount >= 0),
    CHECK (pickup_date = pickup_at::date AND pickup_hour = extract(hour FROM pickup_at)),
    CHECK (duration_seconds = trunc(extract(epoch FROM (dropoff_at - pickup_at)))),
    CHECK (batch_month = date_trunc('month', pickup_at)::date)
);

CREATE TABLE audit.etl_rejected_records (
    run_id bigint NOT NULL REFERENCES audit.etl_batch_runs(id) ON DELETE CASCADE,
    source_row bigint NOT NULL CHECK (source_row >= 0),
    reason text NOT NULL CHECK (reason <> ''),
    record jsonb NOT NULL,
    PRIMARY KEY (run_id, source_row)
);

CREATE TABLE audit.etl_data_quality_metrics (
    run_id bigint NOT NULL REFERENCES audit.etl_batch_runs(id) ON DELETE CASCADE,
    metric_name text NOT NULL CHECK (metric_name <> ''),
    metric_value bigint NOT NULL CHECK (metric_value >= 0),
    PRIMARY KEY (run_id, metric_name)
);

CREATE INDEX fact_trips_pickup_at_idx ON warehouse.fact_trips (pickup_at DESC, id DESC);
CREATE INDEX fact_trips_month_zone_at_idx ON warehouse.fact_trips (batch_month, pickup_zone_id, pickup_at);
CREATE INDEX fact_trips_dropoff_zone_idx ON warehouse.fact_trips (dropoff_zone_id);
CREATE INDEX etl_batch_runs_month_status_idx ON audit.etl_batch_runs (batch_month, status, finished_at DESC, id DESC);
