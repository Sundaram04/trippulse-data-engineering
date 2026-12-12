package com.trippulse.api.validation;

import io.swagger.v3.oas.annotations.media.Schema;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.Pattern;

public record TripQuery(
        @Schema(example = "2024-01") @Pattern(regexp = Inputs.MONTH) String month,
        @Min(1) @Max(265) Short pickupZoneId,
        @Min(1) @Max(265) Short dropoffZoneId,
        @Min(0) @Max(6) Short paymentTypeId,
        @Min(0) @Max(23) Short hour,
        @Schema(defaultValue = "0") @Min(0) @Max(Inputs.MAX_PAGE) Integer page,
        @Schema(defaultValue = "20") @Min(1) @Max(Inputs.MAX_PAGE_SIZE) Integer size,
        @Schema(defaultValue = "pickupAt", allowableValues = {
                "id", "pickupAt", "dropoffAt", "fareAmount", "distanceMiles", "durationSeconds"})
        @Pattern(regexp = "id|pickupAt|dropoffAt|fareAmount|distanceMiles|durationSeconds") String sort,
        @Schema(defaultValue = "desc", allowableValues = {"asc", "desc"})
        @Pattern(regexp = "asc|desc") String direction) {
    public TripQuery {
        page = page == null ? 0 : page;
        size = size == null ? 20 : size;
        sort = sort == null ? "pickupAt" : sort;
        direction = direction == null ? "desc" : direction;
    }
}
