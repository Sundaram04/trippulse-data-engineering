package com.trippulse.api;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.header;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.trippulse.api.config.RequestLoggingFilter;
import com.trippulse.api.controller.HealthController;
import com.trippulse.api.controller.TripController;
import com.trippulse.api.dto.PageResponse;
import com.trippulse.api.dto.TripResponse;
import com.trippulse.api.exception.ApiExceptionHandler;
import com.trippulse.api.exception.ResourceNotFoundException;
import com.trippulse.api.service.TripService;
import com.trippulse.api.service.WarehouseHealthService;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import org.springframework.dao.DataAccessResourceFailureException;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

class TripControllerTest {
    private final TripService trips = mock(TripService.class);
    private final WarehouseHealthService warehouse = mock(WarehouseHealthService.class);
    private MockMvc mvc;

    @BeforeEach
    void setUp() {
        mvc = MockMvcBuilders.standaloneSetup(new TripController(trips), new HealthController(warehouse))
                .setControllerAdvice(new ApiExceptionHandler())
                .addFilters(new RequestLoggingFilter())
                .build();
    }

    @Test
    void serializesStablePageAndTripWallClockTime() throws Exception {
        var trip = new TripResponse(8L, "2024-01", LocalDateTime.parse("2024-01-01T09:12:20"),
                LocalDateTime.parse("2024-01-01T09:16:20"), (short) 100, (short) 101, (short) 2,
                new BigDecimal("1.250"), new BigDecimal("9.50"), new BigDecimal("13.00"), 240,
                (short) 1, (short) 2);
        when(trips.findTrips(any())).thenReturn(new PageResponse<>(List.of(trip), 0, 20, 1, 1));

        mvc.perform(get("/api/v1/trips"))
                .andExpect(status().isOk())
                .andExpect(header().exists("X-Request-Id"))
                .andExpect(jsonPath("$.items[0].id").value(8))
                .andExpect(jsonPath("$.items[0].pickupAt").value("2024-01-01T09:12:20"))
                .andExpect(jsonPath("$.items[0].fingerprint").doesNotExist())
                .andExpect(jsonPath("$.totalElements").value(1))
                .andExpect(jsonPath("$.totalPages").value(1));
    }

    @ParameterizedTest
    @CsvSource({"size,0", "size,101", "page,-1", "page,100001", "hour,24", "pickupZoneId,0",
            "dropoffZoneId,266", "paymentTypeId,-1", "month,2024-13", "sort,passengerCount",
            "direction,sideways"})
    void rejectsInvalidQueryValues(String parameter, String value) throws Exception {
        mvc.perform(get("/api/v1/trips").param(parameter, value))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.status").value(400));
    }

    @Test
    void rejectsNonPositiveTripId() throws Exception {
        mvc.perform(get("/api/v1/trips/0"))
                .andExpect(status().isBadRequest());
    }

    @Test
    void reportsTheParameterNameForMalformedId() throws Exception {
        mvc.perform(get("/api/v1/trips/not-a-number"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.invalidParameters[0]").value("id"));
    }

    @Test
    void missingTripReturnsAnHttpProblem() throws Exception {
        when(trips.findTrip(94L)).thenThrow(new ResourceNotFoundException("Trip 94 was not found"));

        mvc.perform(get("/api/v1/trips/94"))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.status").value(404))
                .andExpect(jsonPath("$.detail").value("Trip 94 was not found"));
    }

    @Test
    void databaseFailuresDoNotExposeInfrastructureDetails() throws Exception {
        when(trips.findTrips(any())).thenThrow(new DataAccessResourceFailureException("private database details"));

        mvc.perform(get("/api/v1/trips"))
                .andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.detail").value("Warehouse data is temporarily unavailable."));
    }

    @Test
    void readinessFailureReturnsServiceUnavailable() throws Exception {
        when(warehouse.ready()).thenReturn(false);

        mvc.perform(get("/api/v1/health"))
                .andExpect(status().isServiceUnavailable())
                .andExpect(jsonPath("$.status").value("DOWN"))
                .andExpect(jsonPath("$.database").value("DOWN"));
    }
}
