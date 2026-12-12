package com.trippulse.api.service;

import static com.trippulse.api.validation.Inputs.firstDayOfMonth;

import com.trippulse.api.dto.AnalyticsResponses.BoroughDemand;
import com.trippulse.api.dto.AnalyticsResponses.FareSummary;
import com.trippulse.api.dto.AnalyticsResponses.HourDemand;
import com.trippulse.api.dto.AnalyticsResponses.MonthDemand;
import com.trippulse.api.dto.AnalyticsResponses.PaymentDemand;
import com.trippulse.api.dto.AnalyticsResponses.RouteDemand;
import com.trippulse.api.dto.AnalyticsResponses.Summary;
import com.trippulse.api.dto.AnalyticsResponses.ZoneDemand;
import com.trippulse.api.repository.AnalyticsRepository;
import java.util.List;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
@Transactional(readOnly = true)
public class AnalyticsService {
    private final AnalyticsRepository repository;

    public AnalyticsService(AnalyticsRepository repository) {
        this.repository = repository;
    }

    public Summary summary() { return repository.summary(); }
    public List<MonthDemand> monthlyDemand() { return repository.monthlyDemand(); }
    public List<FareSummary> fares() { return repository.fares(); }

    public List<HourDemand> hourlyDemand(String month) {
        return repository.hourlyDemand(firstDayOfMonth(month));
    }

    public List<ZoneDemand> topZones(String month, int limit) {
        return repository.topZones(firstDayOfMonth(month), limit);
    }

    public List<HourDemand> peakHours(String month, int limit) {
        return repository.peakHours(firstDayOfMonth(month), limit);
    }

    public List<PaymentDemand> paymentTypes(String month) {
        return repository.paymentTypes(firstDayOfMonth(month));
    }

    public List<RouteDemand> routes(String month, int limit) {
        return repository.routes(firstDayOfMonth(month), limit);
    }

    public List<BoroughDemand> boroughs(String month) {
        return repository.boroughs(firstDayOfMonth(month));
    }
}
