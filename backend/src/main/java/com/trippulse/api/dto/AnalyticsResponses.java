package com.trippulse.api.dto;

import java.math.BigDecimal;

public final class AnalyticsResponses {
    private AnalyticsResponses() {}

    public record Summary(
            long inputCount,
            long acceptedCount,
            long rejectedCount,
            long duplicateCount,
            long tripCount,
            long batchCount,
            BigDecimal dataQualityPercent,
            BigDecimal averageDistanceMiles,
            BigDecimal averageDurationSeconds,
            BigDecimal averageFareAmount,
            Short peakHour,
            Short busiestPickupZoneId,
            String busiestPickupZone) {}

    public record HourDemand(short hour, long tripCount) {}
    public record MonthDemand(String month, long tripCount) {}
    public record ZoneDemand(short zoneId, String zone, String borough, long tripCount) {}
    public record FareSummary(String month, long tripCount, BigDecimal averageFareAmount,
                              BigDecimal totalFareAmount, BigDecimal totalRecordedAmount) {}
    public record PaymentDemand(short paymentTypeId, String paymentType, long tripCount) {}
    public record RouteDemand(short pickupZoneId, String pickupZone, short dropoffZoneId,
                              String dropoffZone, long tripCount) {}
    public record BoroughDemand(String borough, long tripCount) {}
}
