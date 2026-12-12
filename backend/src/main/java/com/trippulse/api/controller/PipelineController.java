package com.trippulse.api.controller;

import com.trippulse.api.dto.PageResponse;
import com.trippulse.api.dto.PipelineResponses.Batch;
import com.trippulse.api.dto.PipelineResponses.QualityMetric;
import com.trippulse.api.service.PipelineService;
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
@RequestMapping("/api/v1/pipeline")
@Tag(name = "Pipeline", description = "Aggregate audit and validation results")
public class PipelineController {
    private final PipelineService service;

    public PipelineController(PipelineService service) {
        this.service = service;
    }

    @GetMapping("/batches")
    @Operation(summary = "Page through the latest run for each batch month")
    public PageResponse<Batch> batches(
            @Parameter(example = "2024-01") @RequestParam(required = false) @Pattern(regexp = Inputs.MONTH)
            String month,
            @RequestParam(defaultValue = "0") @Min(0) @Max(Inputs.MAX_PAGE) int page,
            @RequestParam(defaultValue = "20") @Min(1) @Max(Inputs.MAX_PAGE_SIZE) int size) {
        return service.batches(month, page, size);
    }

    @GetMapping("/data-quality")
    @Operation(summary = "Read aggregate validation metrics from the latest successful run per month")
    public List<QualityMetric> quality(
            @Parameter(example = "2024-01") @RequestParam(required = false) @Pattern(regexp = Inputs.MONTH)
            String month) {
        return service.quality(month);
    }

    @GetMapping("/execution-history")
    @Operation(summary = "Page through all execution attempts, newest first")
    public PageResponse<Batch> history(
            @Parameter(example = "2024-01") @RequestParam(required = false) @Pattern(regexp = Inputs.MONTH)
            String month,
            @RequestParam(required = false) @Pattern(regexp = "RUNNING|SUCCEEDED|FAILED") String status,
            @RequestParam(defaultValue = "0") @Min(0) @Max(Inputs.MAX_PAGE) int page,
            @RequestParam(defaultValue = "20") @Min(1) @Max(Inputs.MAX_PAGE_SIZE) int size) {
        return service.history(month, status, page, size);
    }
}
