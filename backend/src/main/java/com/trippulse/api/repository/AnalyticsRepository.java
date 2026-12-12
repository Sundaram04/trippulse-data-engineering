package com.trippulse.api.repository;

import com.trippulse.api.dto.AnalyticsResponses.BoroughDemand;
import com.trippulse.api.dto.AnalyticsResponses.FareSummary;
import com.trippulse.api.dto.AnalyticsResponses.HourDemand;
import com.trippulse.api.dto.AnalyticsResponses.MonthDemand;
import com.trippulse.api.dto.AnalyticsResponses.PaymentDemand;
import com.trippulse.api.dto.AnalyticsResponses.RouteDemand;
import com.trippulse.api.dto.AnalyticsResponses.Summary;
import com.trippulse.api.dto.AnalyticsResponses.ZoneDemand;
import com.trippulse.api.entity.Trip;
import java.time.LocalDate;
import java.util.List;
import org.springframework.data.jpa.repository.NativeQuery;
import org.springframework.data.repository.Repository;
import org.springframework.data.repository.query.Param;

public interface AnalyticsRepository extends Repository<Trip, Long> {
    @NativeQuery("""
            WITH accounting AS (
                SELECT coalesce(sum(input_count), 0)::bigint AS input_count,
                       coalesce(sum(accepted_count), 0)::bigint AS accepted_count,
                       coalesce(sum(rejected_count), 0)::bigint AS rejected_count,
                       coalesce(sum(duplicate_count), 0)::bigint AS duplicate_count,
                       count(*) AS batch_count
                FROM analytics.latest_successful_batch
            ), totals AS (
                SELECT count(*) AS trip_count, round(avg(distance_miles), 3) AS average_distance,
                       round(avg(duration_seconds), 2) AS average_duration, round(avg(fare_amount), 2) AS average_fare
                FROM warehouse.fact_trips
            ), peak AS (
                SELECT pickup_hour
                FROM analytics.hourly_zone_demand
                GROUP BY pickup_hour
                ORDER BY sum(trip_count) DESC, pickup_hour
                LIMIT 1
            ), busiest AS (
                SELECT zones.id, zones.name
                FROM analytics.hourly_zone_demand AS demand
                JOIN warehouse.dim_taxi_zone AS zones ON zones.id = demand.pickup_zone_id
                GROUP BY zones.id
                ORDER BY sum(demand.trip_count) DESC, zones.id
                LIMIT 1
            )
            SELECT input_count, accepted_count, rejected_count, duplicate_count, trip_count, batch_count,
                   round(100.0 * accepted_count / nullif(input_count, 0), 2),
                   average_distance, average_duration, average_fare, peak.pickup_hour, busiest.id, busiest.name
            FROM accounting CROSS JOIN totals LEFT JOIN peak ON true LEFT JOIN busiest ON true
            """)
    Summary summary();

    @NativeQuery("""
            SELECT hours.hour, coalesce(sum(demand.trip_count), 0)::bigint
            FROM warehouse.dim_time AS hours
            LEFT JOIN analytics.hourly_zone_demand AS demand ON demand.pickup_hour = hours.hour
                AND (cast(:month AS date) IS NULL OR demand.batch_month = cast(:month AS date))
            GROUP BY hours.hour
            ORDER BY hours.hour
            """)
    List<HourDemand> hourlyDemand(@Param("month") LocalDate month);

    @NativeQuery("""
            SELECT to_char(batch_month, 'YYYY-MM'), trip_count
            FROM analytics.monthly_demand
            ORDER BY batch_month
            """)
    List<MonthDemand> monthlyDemand();

    @NativeQuery("""
            SELECT zones.id, zones.name, zones.borough, sum(demand.trip_count)::bigint
            FROM analytics.hourly_zone_demand AS demand
            JOIN warehouse.dim_taxi_zone AS zones ON zones.id = demand.pickup_zone_id
            WHERE cast(:month AS date) IS NULL OR demand.batch_month = cast(:month AS date)
            GROUP BY zones.id
            ORDER BY sum(demand.trip_count) DESC, zones.id
            LIMIT :limit
            """)
    List<ZoneDemand> topZones(@Param("month") LocalDate month, @Param("limit") int limit);

    @NativeQuery("""
            SELECT pickup_hour, sum(trip_count)::bigint
            FROM analytics.hourly_zone_demand
            WHERE cast(:month AS date) IS NULL OR batch_month = cast(:month AS date)
            GROUP BY pickup_hour
            ORDER BY sum(trip_count) DESC, pickup_hour
            LIMIT :limit
            """)
    List<HourDemand> peakHours(@Param("month") LocalDate month, @Param("limit") int limit);

    @NativeQuery("""
            SELECT to_char(batch_month, 'YYYY-MM'), trip_count, round(average_fare, 2), recorded_fare, recorded_total
            FROM analytics.monthly_demand
            ORDER BY batch_month
            """)
    List<FareSummary> fares();

    @NativeQuery("""
            SELECT payment.id, payment.name, count(*)
            FROM warehouse.fact_trips AS trips
            JOIN warehouse.dim_payment_type AS payment ON payment.id = trips.payment_type_id
            WHERE cast(:month AS date) IS NULL OR trips.batch_month = cast(:month AS date)
            GROUP BY payment.id
            ORDER BY count(*) DESC, payment.id
            """)
    List<PaymentDemand> paymentTypes(@Param("month") LocalDate month);

    @NativeQuery("""
            WITH ranked_routes AS (
                SELECT pickup_zone_id, dropoff_zone_id, count(*) AS trip_count
                FROM warehouse.fact_trips
                WHERE cast(:month AS date) IS NULL OR batch_month = cast(:month AS date)
                GROUP BY pickup_zone_id, dropoff_zone_id
                ORDER BY trip_count DESC, pickup_zone_id, dropoff_zone_id
                LIMIT :limit
            )
            SELECT pickup.id AS pickup_zone_id, pickup.name AS pickup_zone,
                   dropoff.id AS dropoff_zone_id, dropoff.name AS dropoff_zone, ranked.trip_count
            FROM ranked_routes AS ranked
            JOIN warehouse.dim_taxi_zone AS pickup ON pickup.id = ranked.pickup_zone_id
            JOIN warehouse.dim_taxi_zone AS dropoff ON dropoff.id = ranked.dropoff_zone_id
            ORDER BY ranked.trip_count DESC, pickup.id, dropoff.id
            """)
    List<RouteDemand> routes(@Param("month") LocalDate month, @Param("limit") int limit);

    @NativeQuery("""
            SELECT zones.borough, sum(demand.trip_count)::bigint
            FROM analytics.hourly_zone_demand AS demand
            JOIN warehouse.dim_taxi_zone AS zones ON zones.id = demand.pickup_zone_id
            WHERE cast(:month AS date) IS NULL OR demand.batch_month = cast(:month AS date)
            GROUP BY zones.borough
            ORDER BY sum(demand.trip_count) DESC, zones.borough
            """)
    List<BoroughDemand> boroughs(@Param("month") LocalDate month);
}
