package com.trippulse.api.controller;

import com.trippulse.api.dto.AnalyticsResponses.BoroughDemand;
import com.trippulse.api.dto.AnalyticsResponses.FareSummary;
import com.trippulse.api.dto.AnalyticsResponses.HourDemand;
import com.trippulse.api.dto.AnalyticsResponses.MonthDemand;
import com.trippulse.api.dto.AnalyticsResponses.PaymentDemand;
import com.trippulse.api.dto.AnalyticsResponses.RouteDemand;
import com.trippulse.api.dto.AnalyticsResponses.Summary;
import com.trippulse.api.dto.AnalyticsResponses.ZoneDemand;
import com.trippulse.api.service.AnalyticsService;
import com.trippulse.api.validation.Inputs;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.Parameter;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.Pattern;
import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1")
@Tag(name = "Analytics", description = "Aggregates over sampled, validated trips")
public class AnalyticsController {
    private final AnalyticsService service;

    public AnalyticsController(AnalyticsService service) {
        this.service = service;
    }

    @GetMapping("/dashboard/summary")
    @Operation(summary = "Review sampled trip volume, accounting and demand leaders",
            description = "Accounting uses the latest successful run for each month. "
                    + "Data quality percentage is the accepted share of sampled inputs.")
    public Summary summary() { return service.summary(); }

    @GetMapping("/analytics/hourly-demand")
    @Operation(summary = "Count pickups for each hour of the New York local day")
    public List<HourDemand> hourlyDemand(
            @Parameter(example = "2024-01") @RequestParam(required = false) @Pattern(regexp = Inputs.MONTH)
            String month) {
        return service.hourlyDemand(month);
    }

    @GetMapping("/analytics/monthly-demand")
    @Operation(summary = "Count pickups by batch month")
    public List<MonthDemand> monthlyDemand() { return service.monthlyDemand(); }

    @GetMapping("/analytics/top-zones")
    @Operation(summary = "Rank zones by sampled pickup count")
    public List<ZoneDemand> topZones(
            @Parameter(example = "2024-01") @RequestParam(required = false) @Pattern(regexp = Inputs.MONTH)
            String month, @RequestParam(defaultValue = "10") @Min(1) @Max(100) int limit) {
        return service.topZones(month, limit);
    }

    @GetMapping("/analytics/peak-hours")
    @Operation(summary = "Rank New York local pickup hours by sampled demand")
    public List<HourDemand> peakHours(
            @Parameter(example = "2024-01") @RequestParam(required = false) @Pattern(regexp = Inputs.MONTH)
            String month, @RequestParam(defaultValue = "5") @Min(1) @Max(24) int limit) {
        return service.peakHours(month, limit);
    }

    @GetMapping("/analytics/fares")
    @Operation(summary = "Summarize monthly sampled fares and recorded totals in USD",
            description = "Amounts reflect the warehouse's treatment of signed fare adjustments.")
    public List<FareSummary> fares() { return service.fares(); }

    @GetMapping("/analytics/payment-types")
    @Operation(summary = "Count sampled trips by recorded payment type")
    public List<PaymentDemand> paymentTypes(
            @Parameter(example = "2024-01") @RequestParam(required = false) @Pattern(regexp = Inputs.MONTH)
            String month) {
        return service.paymentTypes(month);
    }

    @GetMapping("/analytics/routes")
    @Operation(summary = "Rank pickup and drop-off combinations")
    public List<RouteDemand> routes(
            @Parameter(example = "2024-01") @RequestParam(required = false) @Pattern(regexp = Inputs.MONTH)
            String month, @RequestParam(defaultValue = "10") @Min(1) @Max(100) int limit) {
        return service.routes(month, limit);
    }

    @GetMapping("/analytics/boroughs")
    @Operation(summary = "Count sampled pickups by borough")
    public List<BoroughDemand> boroughs(
            @Parameter(example = "2024-01") @RequestParam(required = false) @Pattern(regexp = Inputs.MONTH)
            String month) {
        return service.boroughs(month);
    }
}
