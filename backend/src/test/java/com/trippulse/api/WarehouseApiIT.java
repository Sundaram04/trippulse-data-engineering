package com.trippulse.api;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.redirectedUrl;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

import com.trippulse.api.config.RequestLoggingFilter;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.sql.DriverManager;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestInstance;
import org.springframework.boot.builder.SpringApplicationBuilder;
import org.springframework.context.ConfigurableApplicationContext;
import org.springframework.core.io.ClassPathResource;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;
import org.testcontainers.postgresql.PostgreSQLContainer;

@TestInstance(TestInstance.Lifecycle.PER_CLASS)
class WarehouseApiIT {
    private MockMvc mvc;
    private PostgreSQLContainer postgres;
    private ConfigurableApplicationContext context;

    @BeforeAll
    void provisionWarehouse() throws Exception {
        String url = System.getenv("TRIPPULSE_TEST_DATASOURCE_URL");
        String user;
        String password;
        if (url == null) {
            postgres = new PostgreSQLContainer("postgres:17.9-bookworm");
            postgres.start();
            url = postgres.getJdbcUrl();
            user = postgres.getUsername();
            password = postgres.getPassword();
        } else {
            user = System.getenv("TRIPPULSE_TEST_DATASOURCE_USERNAME");
            password = System.getenv("TRIPPULSE_TEST_DATASOURCE_PASSWORD");
        }
        try (var connection = DriverManager.getConnection(url, user, password);
             var statement = connection.createStatement();
             var migrations = Files.list(Path.of("../database/migrations"))) {
            for (Path migration : migrations.filter(path -> path.getFileName().toString().matches("V.*[.]sql"))
                    .sorted().toList()) {
                statement.execute(Files.readString(migration));
            }
            try (var fixture = new ClassPathResource("warehouse-test-fixture.sql").getInputStream()) {
                statement.execute(new String(fixture.readAllBytes(), StandardCharsets.UTF_8));
            }
        }
        context = new SpringApplicationBuilder(TripPulseApplication.class)
                .run("--server.port=0", "--spring.datasource.url=" + url,
                        "--spring.datasource.username=" + user, "--spring.datasource.password=" + password);
        mvc = MockMvcBuilders.webAppContextSetup((WebApplicationContext) context)
                .addFilters(context.getBean(RequestLoggingFilter.class))
                .build();
    }

    @Test
    void groupsTripsAndDoesNotDoubleCountRerunsOrFailedBatchesInSummary() throws Exception {
        mvc.perform(get("/api/v1/dashboard/summary"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.inputCount").value(6))
                .andExpect(jsonPath("$.acceptedCount").value(3))
                .andExpect(jsonPath("$.rejectedCount").value(2))
                .andExpect(jsonPath("$.duplicateCount").value(1))
                .andExpect(jsonPath("$.tripCount").value(3))
                .andExpect(jsonPath("$.batchCount").value(2))
                .andExpect(jsonPath("$.dataQualityPercent").value(50))
                .andExpect(jsonPath("$.averageDistanceMiles").value(2.0))
                .andExpect(jsonPath("$.averageDurationSeconds").value(300.0))
                .andExpect(jsonPath("$.averageFareAmount").value(12.0))
                .andExpect(jsonPath("$.peakHour").value(9))
                .andExpect(jsonPath("$.busiestPickupZoneId").value(100))
                .andExpect(jsonPath("$.busiestPickupZone").value("Midtown"));
    }

    @Test
    void combinesFiltersAndSortsRealTripRowsAcrossPages() throws Exception {
        mvc.perform(get("/api/v1/trips")
                        .param("month", "2024-01").param("pickupZoneId", "100").param("hour", "9")
                        .param("dropoffZoneId", "101").param("paymentTypeId", "1")
                        .param("sort", "fareAmount").param("direction", "asc").param("size", "1").param("page", "1"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.totalElements").value(2))
                .andExpect(jsonPath("$.totalPages").value(2))
                .andExpect(jsonPath("$.items[0].id").value(2))
                .andExpect(jsonPath("$.items[0].fareAmount").value(12.0))
                .andExpect(jsonPath("$.items[0].passengerCount").isEmpty());
        mvc.perform(get("/api/v1/trips/1"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.pickupAt").value("2024-01-10T09:00:00"))
                .andExpect(jsonPath("$.dropoffZoneId").value(101))
                .andExpect(jsonPath("$.durationSeconds").value(240))
                .andExpect(jsonPath("$.fingerprint").doesNotExist());
        mvc.perform(get("/api/v1/trips/999")).andExpect(status().isNotFound());
    }

    @Test
    void sortsAnUnfilteredPageByWarehouseId() throws Exception {
        mvc.perform(get("/api/v1/trips").param("sort", "id"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.totalElements").value(3))
                .andExpect(jsonPath("$.items[0].id").value(3))
                .andExpect(jsonPath("$.items[2].id").value(1));
    }

    @Test
    void servesTimezoneLocalHourSeriesIncludingZeroCounts() throws Exception {
        mvc.perform(get("/api/v1/analytics/hourly-demand").param("month", "2024-01"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(24))
                .andExpect(jsonPath("$[8].tripCount").value(0))
                .andExpect(jsonPath("$[9].hour").value(9))
                .andExpect(jsonPath("$[9].tripCount").value(2))
                .andExpect(jsonPath("$[17].tripCount").value(0));
        mvc.perform(get("/api/v1/analytics/peak-hours").param("limit", "1"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(1))
                .andExpect(jsonPath("$[0].hour").value(9))
                .andExpect(jsonPath("$[0].tripCount").value(2));
        mvc.perform(get("/api/v1/analytics/peak-hours").param("limit", "25"))
                .andExpect(status().isBadRequest());
    }

    @Test
    void returnsMonthlyTrendAndFareTotalsInChronologicalOrder() throws Exception {
        mvc.perform(get("/api/v1/analytics/monthly-demand"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].month").value("2024-01"))
                .andExpect(jsonPath("$[0].tripCount").value(2))
                .andExpect(jsonPath("$[1].month").value("2024-02"))
                .andExpect(jsonPath("$[1].tripCount").value(1));
        mvc.perform(get("/api/v1/analytics/fares"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].averageFareAmount").value(10.0))
                .andExpect(jsonPath("$[0].totalFareAmount").value(20.0))
                .andExpect(jsonPath("$[0].totalRecordedAmount").value(24.0));
    }

    @Test
    void ranksDimensionsAndAppliesMonthFilters() throws Exception {
        mvc.perform(get("/api/v1/analytics/top-zones").param("month", "2024-02"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(1))
                .andExpect(jsonPath("$[0].zoneId").value(101))
                .andExpect(jsonPath("$[0].borough").value("Queens"));
        mvc.perform(get("/api/v1/analytics/payment-types"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].paymentType").value("Credit card"))
                .andExpect(jsonPath("$[0].tripCount").value(2));
        mvc.perform(get("/api/v1/analytics/routes").param("limit", "1"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].pickupZone").value("Midtown"))
                .andExpect(jsonPath("$[0].dropoffZone").value("Airport"))
                .andExpect(jsonPath("$[0].tripCount").value(2));
        mvc.perform(get("/api/v1/analytics/boroughs").param("month", "2024-01"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].borough").value("Manhattan"))
                .andExpect(jsonPath("$[0].tripCount").value(2));
        mvc.perform(get("/api/v1/analytics/boroughs").param("month", "2024-00"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.invalidParameters[0]").value("month"));
    }

    @Test
    void distinguishesBatchStatusLatestSuccessfulQualityAndAllExecutions() throws Exception {
        mvc.perform(get("/api/v1/pipeline/batches").param("month", "2024-01"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.totalElements").value(1))
                .andExpect(jsonPath("$.items[0].runKey").value("jan-failed"))
                .andExpect(jsonPath("$.items[0].status").value("FAILED"))
                .andExpect(jsonPath("$.items[0].errorMessage").doesNotExist());
        mvc.perform(get("/api/v1/pipeline/execution-history").param("status", "SUCCEEDED").param("size", "1"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.totalElements").value(3))
                .andExpect(jsonPath("$.items[0].runKey").value("feb-initial"))
                .andExpect(jsonPath("$.items[0].finishedAt").value("2024-08-01T15:00:03Z"));
        mvc.perform(get("/api/v1/pipeline/execution-history").param("status", "anything"))
                .andExpect(status().isBadRequest());
        mvc.perform(get("/api/v1/pipeline/data-quality").param("month", "2024-01"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(1))
                .andExpect(jsonPath("$[0].metricName").value("reject.invalid_timestamp"))
                .andExpect(jsonPath("$[0].metricValue").value(1));
    }

    @Test
    void capturesAllMonthsAndAttemptsWithoutPipelineFilters() throws Exception {
        mvc.perform(get("/api/v1/pipeline/batches"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.totalElements").value(2));
        mvc.perform(get("/api/v1/pipeline/execution-history"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.totalElements").value(4));
        mvc.perform(get("/api/v1/pipeline/data-quality"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.length()").value(2))
                .andExpect(jsonPath("$[0].month").value("2024-01"))
                .andExpect(jsonPath("$[1].month").value("2024-02"));
    }

    @Test
    void publishesOpenApiAndWarehouseReadiness() throws Exception {
        mvc.perform(get("/api/v1/health"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("UP"))
                .andExpect(jsonPath("$.database").value("UP"));
        mvc.perform(get("/v3/api-docs"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.paths.length()").value(15))
                .andExpect(jsonPath("$.paths['/api/v1/trips'].get.responses['200'].content.*.schema").exists())
                .andExpect(jsonPath("$.paths['/api/v1/trips/{id}'].get.responses['200'].content.*.schema").exists())
                .andExpect(jsonPath("$.paths['/api/v1/health'].get.responses['200'].content.*.schema").exists())
                .andExpect(jsonPath("$.components.schemas.TripResponse.properties.id").exists());
        mvc.perform(get("/swagger-ui.html"))
                .andExpect(status().isFound())
                .andExpect(redirectedUrl("/swagger-ui/index.html"));
    }

    @AfterAll
    void stopWarehouse() {
        try {
            if (context != null) {
                context.close();
            }
        } finally {
            if (postgres != null) {
                postgres.stop();
            }
        }
    }
}
