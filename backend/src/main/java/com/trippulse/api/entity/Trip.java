package com.trippulse.api.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import org.hibernate.annotations.Immutable;

@Entity
@Immutable
@Table(schema = "warehouse", name = "fact_trips")
public class Trip {
    @Id
    private Long id;
    @Column(name = "batch_month")
    private LocalDate batchMonth;
    @Column(name = "pickup_at")
    private LocalDateTime pickupAt;
    @Column(name = "dropoff_at")
    private LocalDateTime dropoffAt;
    @Column(name = "pickup_zone_id")
    private Short pickupZoneId;
    @Column(name = "dropoff_zone_id")
    private Short dropoffZoneId;
    @Column(name = "pickup_hour")
    private Short pickupHour;
    @Column(name = "passenger_count")
    private Short passengerCount;
    @Column(name = "distance_miles")
    private BigDecimal distanceMiles;
    @Column(name = "fare_amount")
    private BigDecimal fareAmount;
    @Column(name = "total_amount")
    private BigDecimal totalAmount;
    @Column(name = "duration_seconds")
    private Integer durationSeconds;
    @Column(name = "payment_type_id")
    private Short paymentTypeId;
    @Column(name = "vendor_id")
    private Short vendorId;

    protected Trip() {}

    public Long getId() { return id; }
    public LocalDate getBatchMonth() { return batchMonth; }
    public LocalDateTime getPickupAt() { return pickupAt; }
    public LocalDateTime getDropoffAt() { return dropoffAt; }
    public Short getPickupZoneId() { return pickupZoneId; }
    public Short getDropoffZoneId() { return dropoffZoneId; }
    public Short getPassengerCount() { return passengerCount; }
    public BigDecimal getDistanceMiles() { return distanceMiles; }
    public BigDecimal getFareAmount() { return fareAmount; }
    public BigDecimal getTotalAmount() { return totalAmount; }
    public Integer getDurationSeconds() { return durationSeconds; }
    public Short getPaymentTypeId() { return paymentTypeId; }
    public Short getVendorId() { return vendorId; }
}
