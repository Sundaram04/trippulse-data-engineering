package com.trippulse.api.controller;

import com.trippulse.api.service.WarehouseHealthService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.responses.ApiResponse;
import io.swagger.v3.oas.annotations.tags.Tag;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@Tag(name = "Health")
public class HealthController {
    private final WarehouseHealthService warehouse;

    public HealthController(WarehouseHealthService warehouse) {
        this.warehouse = warehouse;
    }

    @GetMapping("/api/v1/health")
    @Operation(summary = "Check warehouse connectivity and access to the reporting schemas")
    @ApiResponse(responseCode = "200", description = "Warehouse is ready", useReturnTypeSchema = true)
    @ApiResponse(responseCode = "503", description = "The warehouse is unreachable or unready",
            useReturnTypeSchema = true)
    public ResponseEntity<HealthResponse> health() {
        if (warehouse.ready()) {
            return ResponseEntity.ok(new HealthResponse("UP", "UP"));
        }
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).body(new HealthResponse("DOWN", "DOWN"));
    }

    public record HealthResponse(String status, String database) {}
}
