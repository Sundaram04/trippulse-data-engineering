package com.trippulse.api.service;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.dao.DataAccessException;
import org.springframework.jdbc.core.simple.JdbcClient;
import org.springframework.stereotype.Service;

@Service
public class WarehouseHealthService {
    private static final Logger LOG = LoggerFactory.getLogger(WarehouseHealthService.class);
    private final JdbcClient jdbc;

    public WarehouseHealthService(JdbcClient jdbc) {
        this.jdbc = jdbc;
    }

    public boolean ready() {
        try {
            jdbc.sql("""
                    SELECT 1
                    FROM warehouse.fact_trips, analytics.hourly_zone_demand, audit.etl_batch_runs
                    LIMIT 0
                    """).query(Integer.class).list();
            return true;
        } catch (DataAccessException exception) {
            LOG.atWarn().addKeyValue("exception_type", exception.getClass().getSimpleName())
                    .log("Warehouse readiness query failed");
            return false;
        }
    }
}
