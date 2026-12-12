package com.trippulse.api.controller;

import com.trippulse.api.dto.PageResponse;
import com.trippulse.api.dto.TripResponse;
import com.trippulse.api.service.TripService;
import com.trippulse.api.validation.TripQuery;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.responses.ApiResponse;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Positive;
import org.springdoc.core.annotations.ParameterObject;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.ModelAttribute;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
@RequestMapping("/api/v1/trips")
@Tag(name = "Trips", description = "Trip-level reads for local and CI verification")
public class TripController {
    private final TripService service;

    public TripController(TripService service) {
        this.service = service;
    }

    @GetMapping
    @Operation(summary = "Page through trips", description = "Filters are combined with AND. Pages are zero-based.")
    @ApiResponse(responseCode = "200", description = "A page of matching trips", useReturnTypeSchema = true)
    @ApiResponse(responseCode = "400", description = "Invalid filters, page or sorting parameters")
    public PageResponse<TripResponse> trips(@Valid @ModelAttribute @ParameterObject TripQuery query) {
        return service.findTrips(query);
    }

    @GetMapping("/{id}")
    @Operation(summary = "Find a trip by warehouse ID")
    @ApiResponse(responseCode = "200", description = "The matching trip", useReturnTypeSchema = true)
    @ApiResponse(responseCode = "400", description = "ID must be a positive integer")
    @ApiResponse(responseCode = "404", description = "Trip does not exist")
    public TripResponse trip(@PathVariable @Positive long id) {
        return service.findTrip(id);
    }
}
