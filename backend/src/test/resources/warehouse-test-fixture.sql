INSERT INTO warehouse.dim_taxi_zone(id, name, borough) VALUES
    (100, 'Midtown', 'Manhattan'), (101, 'Airport', 'Queens');
INSERT INTO warehouse.dim_date(day) VALUES ('2024-01-10'), ('2024-01-20'), ('2024-02-05');

INSERT INTO warehouse.fact_trips(fingerprint, batch_month, pickup_at, dropoff_at, pickup_date, pickup_hour,
    pickup_zone_id, dropoff_zone_id, passenger_count, distance_miles, fare_amount, total_amount,
    duration_seconds, payment_type_id, vendor_id)
VALUES
    (repeat('a',64), '2024-01-01', '2024-01-10 09:00', '2024-01-10 09:04', '2024-01-10', 9,
        100, 101, 1, 1.5, 8.0, 10.0, 240, 1, 2),
    (repeat('b',64), '2024-01-01', '2024-01-20 09:05', '2024-01-20 09:10', '2024-01-20', 9,
        100, 101, null, 2.0, 12.0, 14.0, 300, 1, 2),
    (repeat('c',64), '2024-02-01', '2024-02-05 17:30', '2024-02-05 17:36', '2024-02-05', 17,
        101, 100, 2, 2.5, 16.0, 18.0, 360, 2, 1);

INSERT INTO audit.etl_batch_runs(run_key, batch_month, status, input_count, accepted_count, rejected_count,
    duplicate_count, inserted_count, source_sha256, source_row_count, sample_sha256, dataset_fingerprint,
    started_at, finished_at, duration_seconds)
VALUES
    ('jan-initial', '2024-01-01', 'SUCCEEDED', 4, 2, 1, 1, 2,
        repeat('a',64), 100, repeat('a',64), repeat('a',64), '2024-08-01 12:00+00', '2024-08-01 12:00:03+00', 3.0),
    ('jan-rerun', '2024-01-01', 'SUCCEEDED', 4, 2, 1, 1, 0,
        repeat('a',64), 100, repeat('a',64), repeat('a',64), '2024-08-01 13:00+00', '2024-08-01 13:00:02+00', 2.0),
    ('jan-failed', '2024-01-01', 'FAILED', 0, 0, 0, 0, 0,
        null, null, null, null, '2024-08-01 14:00+00', '2024-08-01 14:00:01+00', 1.0),
    ('feb-initial', '2024-02-01', 'SUCCEEDED', 2, 1, 1, 0, 1,
        repeat('b',64), 110, repeat('b',64), repeat('b',64), '2024-08-01 15:00+00', '2024-08-01 15:00:03+00', 3.0);
INSERT INTO audit.etl_data_quality_metrics(run_id, metric_name, metric_value)
    SELECT id, 'reject.invalid_timestamp', 1 FROM audit.etl_batch_runs WHERE run_key IN ('jan-rerun', 'feb-initial');

REFRESH MATERIALIZED VIEW analytics.hourly_zone_demand;
