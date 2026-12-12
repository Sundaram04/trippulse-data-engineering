package com.trippulse.api.mapper;

import com.trippulse.api.dto.TripResponse;
import com.trippulse.api.entity.Trip;
import java.time.YearMonth;
import org.springframework.stereotype.Component;

@Component
public class TripMapper {
    public TripResponse toResponse(Trip trip) {
        return new TripResponse(trip.getId(), YearMonth.from(trip.getBatchMonth()).toString(),
                trip.getPickupAt(), trip.getDropoffAt(), trip.getPickupZoneId(), trip.getDropoffZoneId(),
                trip.getPassengerCount(), trip.getDistanceMiles(), trip.getFareAmount(), trip.getTotalAmount(),
                trip.getDurationSeconds(), trip.getPaymentTypeId(), trip.getVendorId());
    }
}
