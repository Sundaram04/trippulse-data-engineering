package com.trippulse.api.dto;

import java.math.BigDecimal;
import java.time.Instant;

public final class PipelineResponses {
    private PipelineResponses() {}

    public record Batch(long id, String runKey, String month, String status, long inputCount, long acceptedCount,
                        long rejectedCount, long duplicateCount, long insertedCount, Instant startedAt,
                        Instant finishedAt, BigDecimal durationSeconds) {}

    public record QualityMetric(String month, String metricName, long metricValue) {}
}
