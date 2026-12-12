package com.trippulse.api.repository;

import com.trippulse.api.entity.Trip;
import com.trippulse.api.validation.Inputs;
import com.trippulse.api.validation.TripQuery;
import jakarta.persistence.criteria.CriteriaBuilder;
import jakarta.persistence.criteria.Predicate;
import jakarta.persistence.criteria.Root;
import java.util.ArrayList;
import java.util.List;
import org.springframework.data.jpa.domain.Specification;

public final class TripSpecifications {
    private TripSpecifications() {}

    public static Specification<Trip> matching(TripQuery filters) {
        return (root, query, builder) -> {
            List<Predicate> predicates = new ArrayList<>();
            addIfPresent(predicates, builder, root, "batchMonth", Inputs.firstDayOfMonth(filters.month()));
            addIfPresent(predicates, builder, root, "pickupZoneId", filters.pickupZoneId());
            addIfPresent(predicates, builder, root, "dropoffZoneId", filters.dropoffZoneId());
            addIfPresent(predicates, builder, root, "paymentTypeId", filters.paymentTypeId());
            addIfPresent(predicates, builder, root, "pickupHour", filters.hour());
            return builder.and(predicates);
        };
    }

    private static void addIfPresent(List<Predicate> predicates, CriteriaBuilder builder, Root<Trip> root,
                                     String property, Object value) {
        if (value != null) {
            predicates.add(builder.equal(root.get(property), value));
        }
    }
}
