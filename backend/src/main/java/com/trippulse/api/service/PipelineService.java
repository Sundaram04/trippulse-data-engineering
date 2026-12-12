package com.trippulse.api.service;

import static com.trippulse.api.validation.Inputs.firstDayOfMonth;

import com.trippulse.api.dto.PageResponse;
import com.trippulse.api.dto.PipelineResponses.Batch;
import com.trippulse.api.dto.PipelineResponses.QualityMetric;
import com.trippulse.api.mapper.BatchRunMapper;
import com.trippulse.api.repository.BatchRunRepository;
import java.util.List;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;

@Service
@Transactional(readOnly = true, isolation = Isolation.REPEATABLE_READ)
public class PipelineService {
    private static final Sort NEWEST_FIRST = Sort.by(Sort.Direction.DESC, "startedAt", "id");
    private final BatchRunRepository runs;
    private final BatchRunMapper mapper;

    public PipelineService(BatchRunRepository runs, BatchRunMapper mapper) {
        this.runs = runs;
        this.mapper = mapper;
    }

    public PageResponse<Batch> batches(String month, int page, int size) {
        return PageResponse.from(runs.latest(firstDayOfMonth(month), PageRequest.of(page, size, NEWEST_FIRST))
                .map(mapper::toResponse));
    }

    public PageResponse<Batch> history(String month, String status, int page, int size) {
        return PageResponse.from(runs.history(firstDayOfMonth(month), status, PageRequest.of(page, size, NEWEST_FIRST))
                .map(mapper::toResponse));
    }

    public List<QualityMetric> quality(String month) {
        return runs.quality(firstDayOfMonth(month));
    }
}
