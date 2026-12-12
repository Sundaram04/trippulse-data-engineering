package com.trippulse.api.dto;

import io.swagger.v3.oas.annotations.media.Schema;
import java.math.BigDecimal;
import java.time.LocalDateTime;

public record TripResponse(
        long id,
        String month,
        @Schema(type = "string", format = "local-date-time",
                description = "New York local pickup time without a timezone offset", example = "2024-01-01T09:12:20")
        LocalDateTime pickupAt,
        @Schema(type = "string", format = "local-date-time",
                description = "New York local drop-off time without a timezone offset")
        LocalDateTime dropoffAt,
        short pickupZoneId,
        short dropoffZoneId,
        Short passengerCount,
        BigDecimal distanceMiles,
        BigDecimal fareAmount,
        BigDecimal totalAmount,
        int durationSeconds,
        short paymentTypeId,
        short vendorId) {}
