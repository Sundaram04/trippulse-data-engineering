package com.trippulse.api.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.math.BigDecimal;
import java.time.Instant;
import java.time.LocalDate;
import org.hibernate.annotations.Immutable;

@Entity
@Immutable
@Table(schema = "audit", name = "etl_batch_runs")
public class BatchRun {
    @Id
    private Long id;
    @Column(name = "run_key")
    private String runKey;
    @Column(name = "batch_month")
    private LocalDate batchMonth;
    @Column(name = "status")
    private String status;
    @Column(name = "input_count")
    private Long inputCount;
    @Column(name = "accepted_count")
    private Long acceptedCount;
    @Column(name = "rejected_count")
    private Long rejectedCount;
    @Column(name = "duplicate_count")
    private Long duplicateCount;
    @Column(name = "inserted_count")
    private Long insertedCount;
    @Column(name = "started_at")
    private Instant startedAt;
    @Column(name = "finished_at")
    private Instant finishedAt;
    @Column(name = "duration_seconds")
    private BigDecimal durationSeconds;

    protected BatchRun() {}

    public Long getId() { return id; }
    public String getRunKey() { return runKey; }
    public LocalDate getBatchMonth() { return batchMonth; }
    public String getStatus() { return status; }
    public Long getInputCount() { return inputCount; }
    public Long getAcceptedCount() { return acceptedCount; }
    public Long getRejectedCount() { return rejectedCount; }
    public Long getDuplicateCount() { return duplicateCount; }
    public Long getInsertedCount() { return insertedCount; }
    public Instant getStartedAt() { return startedAt; }
    public Instant getFinishedAt() { return finishedAt; }
    public BigDecimal getDurationSeconds() { return durationSeconds; }
}
