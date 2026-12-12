package com.trippulse.api.repository;

import com.trippulse.api.dto.PipelineResponses.QualityMetric;
import com.trippulse.api.entity.BatchRun;
import java.time.LocalDate;
import java.util.List;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.NativeQuery;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.Repository;
import org.springframework.data.repository.query.Param;

public interface BatchRunRepository extends Repository<BatchRun, Long> {
    @Query("""
            SELECT run FROM BatchRun run
            WHERE (cast(:month AS LocalDate) IS NULL OR run.batchMonth = :month)
            AND NOT EXISTS (
                SELECT 1 FROM BatchRun newer WHERE newer.batchMonth = run.batchMonth
                AND (newer.startedAt > run.startedAt OR (newer.startedAt = run.startedAt AND newer.id > run.id))
            )
            """)
    Page<BatchRun> latest(@Param("month") LocalDate month, Pageable pageable);

    @Query("""
            SELECT run FROM BatchRun run
            WHERE (cast(:month AS LocalDate) IS NULL OR run.batchMonth = :month)
            AND (:status IS NULL OR run.status = :status)
            """)
    Page<BatchRun> history(@Param("month") LocalDate month, @Param("status") String status, Pageable pageable);

    @NativeQuery("""
            SELECT to_char(batch.batch_month, 'YYYY-MM'), quality.metric_name, quality.metric_value
            FROM analytics.latest_successful_batch AS batch
            JOIN audit.etl_data_quality_metrics AS quality ON quality.run_id = batch.id
            WHERE cast(:month AS date) IS NULL OR batch.batch_month = cast(:month AS date)
            ORDER BY batch.batch_month, quality.metric_name
            """)
    List<QualityMetric> quality(@Param("month") LocalDate month);
}
