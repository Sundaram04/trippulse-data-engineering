-- All latest completed months with reconciliation against facts and published demand.
WITH warehouse_counts AS (
    SELECT batch_month, count(*) AS facts FROM warehouse.fact_trips GROUP BY 1
), analytics_counts AS (
    SELECT batch_month, sum(trip_count) AS published_trips FROM analytics.hourly_zone_demand GROUP BY 1
)
SELECT b.batch_month, b.input_count, b.accepted_count, b.rejected_count, b.duplicate_count,
       b.inserted_count, coalesce(w.facts, 0) AS facts, coalesce(a.published_trips, 0) AS published_trips,
       b.input_count = b.accepted_count + b.rejected_count + b.duplicate_count
         AND b.accepted_count = coalesce(w.facts, 0)
         AND b.accepted_count = coalesce(a.published_trips, 0) AS reconciled
FROM analytics.latest_successful_batch b
LEFT JOIN warehouse_counts w USING (batch_month)
LEFT JOIN analytics_counts a USING (batch_month)
ORDER BY b.batch_month;

-- Rejected records by primary reason, from the latest successful run per month.
SELECT b.batch_month, r.reason, count(*) AS records
FROM analytics.latest_successful_batch b
JOIN audit.etl_rejected_records r ON r.run_id = b.id
GROUP BY b.batch_month, r.reason ORDER BY b.batch_month, records DESC, r.reason;

-- Per-run counts including zero new rows on repeat executions.
SELECT batch_month, run_key, status, source_sha256, sample_sha256, dataset_fingerprint,
       input_count, accepted_count, rejected_count, duplicate_count, inserted_count, duration_seconds
FROM audit.etl_batch_runs ORDER BY started_at, id;
