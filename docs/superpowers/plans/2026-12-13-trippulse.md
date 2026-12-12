# TripPulse Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal** Build and verify the requested TripPulse warehouse, services and public portfolio release.

**Architecture** TLC Parquet → Airflow/Python/PySpark → PostgreSQL → Spring Boot/Snapshot → React/GitHub Pages.

**Tech Stack** PostgreSQL, Python 3.12, PyArrow, PySpark, Airflow 3, Java 21, Spring Boot, TypeScript, React, Vite, Tailwind, ECharts and GitHub Actions.

**Spec** [TripPulse design](../specs/2026-12-13-trippulse-design.md)

- [ ] Exercise schema drift, exceptional fares, row accounting and database retries with prepared test cases. Implement deterministic sampling, typed transformation, atomically reconciled warehouse load, and duplicate-proof reruns. Verify SQL analytics and index measurements.
- [ ] Exercise API validation, pagination, warehouse integration and missing IDs. Implement the read-only Java API with documented routes, tests and coverage.
- [ ] Exercise aggregation across combined filters, layout/navigation and unavailable data. Implement the eight frontend sections with an actual aggregate/zone-boundary contract and browser tests.
- [ ] Connect warehouse stages in the monthly DAG, validate backfill and rerun behavior, and wire Compose services. Capture repeatable release evidence and safe API samples.
- [ ] Add six workflows, release validation, reusable GitHub snapshot artifacts, runbooks and interview material. Verify each local gate and publish only with a verified GitHub owner and a successful full release run.
