package com.trippulse.api;

import io.swagger.v3.oas.annotations.OpenAPIDefinition;
import io.swagger.v3.oas.annotations.info.Info;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;

@SpringBootApplication
@OpenAPIDefinition(info = @Info(
        title = "TripPulse Warehouse API",
        version = "1.0.0",
        description = "Read-only reporting over the TripPulse sample of NYC TLC Yellow Taxi trips. "
                + "Trip timestamps use New York local wall time. Pipeline timestamps are UTC."))
public class TripPulseApplication {
    public static void main(String[] args) {
        SpringApplication.run(TripPulseApplication.class, args);
    }
}
