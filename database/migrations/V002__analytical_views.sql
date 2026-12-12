CREATE MATERIALIZED VIEW analytics.hourly_zone_demand AS
SELECT batch_month, pickup_date, pickup_zone_id, pickup_hour, count(*) AS trip_count
FROM warehouse.fact_trips
GROUP BY batch_month, pickup_date, pickup_zone_id, pickup_hour;

CREATE UNIQUE INDEX hourly_zone_demand_grain_idx
    ON analytics.hourly_zone_demand (batch_month, pickup_date, pickup_zone_id, pickup_hour);

CREATE VIEW analytics.pickup_demand_cube AS
SELECT trips.batch_month, trips.pickup_zone_id, dates.iso_weekday, trips.pickup_hour, trips.payment_type_id,
       count(*) AS trip_count, sum(trips.distance_miles) AS distance_sum,
       sum(trips.duration_seconds) AS duration_seconds_sum, sum(trips.fare_amount) AS fare_sum,
       sum(trips.total_amount) AS total_sum
FROM warehouse.fact_trips trips
JOIN warehouse.dim_date dates ON dates.day = trips.pickup_date
GROUP BY trips.batch_month, trips.pickup_zone_id, dates.iso_weekday, trips.pickup_hour, trips.payment_type_id;

CREATE VIEW analytics.monthly_demand AS
SELECT batch_month, count(*) AS trip_count, avg(distance_miles) AS average_distance_miles,
       avg(duration_seconds) AS average_duration_seconds, avg(fare_amount) AS average_fare,
       sum(fare_amount) AS recorded_fare, sum(total_amount) AS recorded_total
FROM warehouse.fact_trips
GROUP BY batch_month;

CREATE VIEW analytics.latest_successful_batch AS
SELECT DISTINCT ON (batch_month) *
FROM audit.etl_batch_runs
WHERE status = 'SUCCEEDED'
ORDER BY batch_month, finished_at DESC, id DESC;
