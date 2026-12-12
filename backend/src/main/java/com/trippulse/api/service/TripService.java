package com.trippulse.api.service;

import com.trippulse.api.dto.PageResponse;
import com.trippulse.api.dto.TripResponse;
import com.trippulse.api.exception.ResourceNotFoundException;
import com.trippulse.api.mapper.TripMapper;
import com.trippulse.api.repository.TripRepository;
import com.trippulse.api.repository.TripSpecifications;
import com.trippulse.api.validation.TripQuery;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Transactional;

@Service
@Transactional(readOnly = true, isolation = Isolation.REPEATABLE_READ)
public class TripService {
    private final TripRepository trips;
    private final TripMapper mapper;

    public TripService(TripRepository trips, TripMapper mapper) {
        this.trips = trips;
        this.mapper = mapper;
    }

    public PageResponse<TripResponse> findTrips(TripQuery query) {
        Sort order = Sort.by(Sort.Direction.fromString(query.direction()), query.sort());
        if (!"id".equals(query.sort())) {
            order = order.and(Sort.by("id"));
        }
        var page = trips.findAll(TripSpecifications.matching(query), PageRequest.of(query.page(), query.size(), order));
        return PageResponse.from(page.map(mapper::toResponse));
    }

    public TripResponse findTrip(long id) {
        return trips.findById(id).map(mapper::toResponse)
                .orElseThrow(() -> new ResourceNotFoundException("Trip " + id + " was not found"));
    }
}
