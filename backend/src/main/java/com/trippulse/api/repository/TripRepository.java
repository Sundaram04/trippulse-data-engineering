package com.trippulse.api.repository;

import com.trippulse.api.entity.Trip;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaSpecificationExecutor;
import org.springframework.data.repository.Repository;

public interface TripRepository extends Repository<Trip, Long>, JpaSpecificationExecutor<Trip> {
    Optional<Trip> findById(Long id);
}
