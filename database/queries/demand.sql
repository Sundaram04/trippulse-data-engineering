-- 1. Sampled trips overall.
SELECT count(*) AS sampled_trips FROM warehouse.fact_trips;

-- 2. Sampled trips by source month.
SELECT batch_month, trip_count FROM analytics.monthly_demand ORDER BY batch_month;

-- 3. Trips by NYC pickup date.
SELECT pickup_date, sum(trip_count) AS trips
FROM analytics.hourly_zone_demand GROUP BY 1 ORDER BY 1;

-- 4. Trips by NYC pickup hour, including hours with zero trips.
SELECT t.hour, coalesce(sum(d.trip_count), 0) AS trips
FROM warehouse.dim_time t
LEFT JOIN analytics.hourly_zone_demand d ON d.pickup_hour = t.hour
GROUP BY t.hour ORDER BY t.hour;

-- 5. Pickup zone demand.
SELECT z.id, z.name, z.borough, sum(d.trip_count) AS trips
FROM analytics.hourly_zone_demand d JOIN warehouse.dim_taxi_zone z ON z.id = d.pickup_zone_id
GROUP BY z.id ORDER BY trips DESC, z.id;

-- 6. Drop-off zone demand.
SELECT z.id, z.name, z.borough, count(*) AS trips
FROM warehouse.fact_trips t JOIN warehouse.dim_taxi_zone z ON z.id = t.dropoff_zone_id
GROUP BY z.id ORDER BY trips DESC, z.id;

-- 7. Top ten pickup zones, breaking volume ties by official zone ID.
WITH zone_totals AS (
    SELECT pickup_zone_id, sum(trip_count) AS trips FROM analytics.hourly_zone_demand GROUP BY 1
), ranked AS (
    SELECT *, row_number() OVER (ORDER BY trips DESC, pickup_zone_id) AS row_number FROM zone_totals
)
SELECT r.row_number, r.pickup_zone_id, z.name, r.trips
FROM ranked r JOIN warehouse.dim_taxi_zone z ON z.id = r.pickup_zone_id
WHERE r.row_number <= 10 ORDER BY r.row_number;

-- 8. Top three NYC pickup demand ranks per month, preserving ties.
WITH hours AS (
    SELECT batch_month, pickup_hour, sum(trip_count) AS trips FROM analytics.hourly_zone_demand GROUP BY 1, 2
), ranked AS (
    SELECT *, rank() OVER (PARTITION BY batch_month ORDER BY trips DESC) AS demand_rank FROM hours
)
SELECT * FROM ranked WHERE demand_rank <= 3 ORDER BY batch_month, demand_rank, pickup_hour;

-- 9. Weekday versus weekend demand with per-observed-day normalization.
WITH daily AS (
    SELECT pickup_date, sum(trip_count) AS trips FROM analytics.hourly_zone_demand GROUP BY 1
)
SELECT CASE WHEN d.is_weekend THEN 'Weekend' ELSE 'Weekday' END AS day_type,
       count(*) AS observed_days, sum(daily.trips) AS trips, round(avg(daily.trips), 2) AS average_per_day
FROM daily JOIN warehouse.dim_date d ON d.day = daily.pickup_date
GROUP BY d.is_weekend ORDER BY d.is_weekend;

-- 10–13. Mean distance, mean duration, mean base fare, and total recorded base fare.
SELECT batch_month, trip_count,
       round(average_distance_miles, 3) AS average_distance_miles,
       round(average_duration_seconds, 1) AS average_duration_seconds,
       round(average_fare, 2) AS average_fare_usd,
       recorded_fare AS recorded_base_fare_usd, recorded_total AS recorded_total_charge_usd
FROM analytics.monthly_demand ORDER BY batch_month;

-- 14. Trip share by payment method.
WITH payments AS (
    SELECT payment_type_id, count(*) AS trips FROM warehouse.fact_trips GROUP BY 1
)
SELECT m.id, m.name, p.trips, round(100.0 * p.trips / sum(p.trips) OVER (), 2) AS percentage
FROM payments p JOIN warehouse.dim_payment_type m ON m.id = p.payment_type_id
ORDER BY p.trips DESC, m.id;

-- 15. Passenger counts including unknown counts in their own group.
SELECT passenger_count, count(*) AS trips FROM warehouse.fact_trips GROUP BY 1 ORDER BY 1 NULLS LAST;

-- 16. Month-over-month volume growth for consecutive observed months only.
WITH neighbors AS (
    SELECT *, lag(batch_month) OVER ordered AS prior_month, lag(trip_count) OVER ordered AS prior_trips,
           lead(trip_count) OVER ordered AS next_observed_trips
    FROM analytics.monthly_demand WINDOW ordered AS (ORDER BY batch_month)
)
SELECT batch_month, trip_count, prior_trips, next_observed_trips,
       CASE WHEN batch_month = prior_month + interval '1 month'
            THEN round(100.0 * (trip_count - prior_trips) / nullif(prior_trips, 0), 2) END AS monthly_growth_pct
FROM neighbors ORDER BY batch_month;

-- 17. Airport pickups, drop-offs, and airport-to-airport trips.
WITH airports AS (SELECT id FROM warehouse.dim_taxi_zone WHERE id IN (1, 132, 138))
SELECT batch_month,
       count(*) FILTER (WHERE pickup_zone_id IN (SELECT id FROM airports)) AS airport_pickups,
       count(*) FILTER (WHERE dropoff_zone_id IN (SELECT id FROM airports)) AS airport_dropoffs,
       count(*) FILTER (WHERE pickup_zone_id IN (SELECT id FROM airports) AND dropoff_zone_id IN (SELECT id FROM airports)) AS airport_to_airport
FROM warehouse.fact_trips GROUP BY 1 ORDER BY 1;

-- 18. Borough-wise pickup demand and its share of all sampled trips.
SELECT z.borough, sum(d.trip_count) AS trips,
       round(100.0 * sum(d.trip_count) / sum(sum(d.trip_count)) OVER (), 2) AS pickup_share_pct
FROM analytics.hourly_zone_demand d JOIN warehouse.dim_taxi_zone z ON z.id = d.pickup_zone_id
GROUP BY z.borough ORDER BY trips DESC, z.borough;

-- 19. Twenty high-volume directed zone pairs, excluding single-observation routes.
WITH routes AS (
    SELECT pickup_zone_id, dropoff_zone_id, count(*) AS trips
    FROM warehouse.fact_trips GROUP BY 1, 2 HAVING count(*) >= 2
    ORDER BY trips DESC, pickup_zone_id, dropoff_zone_id LIMIT 20
)
SELECT r.pickup_zone_id, o.name AS pickup_zone, r.dropoff_zone_id, d.name AS dropoff_zone, r.trips
FROM routes r
JOIN warehouse.dim_taxi_zone o ON o.id = r.pickup_zone_id
JOIN warehouse.dim_taxi_zone d ON d.id = r.dropoff_zone_id
ORDER BY r.trips DESC, r.pickup_zone_id, r.dropoff_zone_id;

-- 20. Hourly pickup zone rankings preserving volume ties with no rank gaps.
WITH zone_hours AS (
    SELECT pickup_hour, pickup_zone_id, sum(trip_count) AS trips FROM analytics.hourly_zone_demand GROUP BY 1, 2
), ranked AS (
    SELECT *, dense_rank() OVER (PARTITION BY pickup_hour ORDER BY trips DESC) AS zone_rank FROM zone_hours
)
SELECT r.pickup_hour, r.zone_rank, r.pickup_zone_id, z.name, r.trips
FROM ranked r JOIN warehouse.dim_taxi_zone z ON z.id = r.pickup_zone_id
WHERE r.zone_rank <= 5 ORDER BY r.pickup_hour, r.zone_rank, r.pickup_zone_id;
