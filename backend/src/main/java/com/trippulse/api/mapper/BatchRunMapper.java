package com.trippulse.api.mapper;

import com.trippulse.api.dto.PipelineResponses.Batch;
import com.trippulse.api.entity.BatchRun;
import java.time.YearMonth;
import org.springframework.stereotype.Component;

@Component
public class BatchRunMapper {
    public Batch toResponse(BatchRun run) {
        return new Batch(run.getId(), run.getRunKey(), YearMonth.from(run.getBatchMonth()).toString(),
                run.getStatus(), run.getInputCount(), run.getAcceptedCount(), run.getRejectedCount(),
                run.getDuplicateCount(), run.getInsertedCount(), run.getStartedAt(), run.getFinishedAt(),
                run.getDurationSeconds());
    }
}
