# TripPulse REST API

Start the backend using the [runbook](../runbooks/operations.md). Open [Swagger UI](http://localhost:8080/swagger-ui.html) or [the live OpenAPI document](http://localhost:8080/v3/api-docs). The dashboard API section records aggregate examples from a verified pipeline run.

- `GET /api/v1/dashboard/summary` aggregates reconciled runs and warehouse trip metrics.
- `GET /api/v1/trips` supports pagination, an allowlisted sort and trip filters. OpenAPI lists the exact parameter names and supported ranges.
- `GET /api/v1/trips/{id}` returns a trip or a 404 problem response.
- `GET /api/v1/analytics/{hourly-demand,monthly-demand,top-zones,peak-hours,fares,payment-types,routes,boroughs}` returns warehouse demand and fare aggregations. The OpenAPI contract lists supported month and limit parameters by endpoint.
- `GET /api/v1/pipeline/{batches,data-quality,execution-history}` returns batch state, latest quality summaries or execution history.
- `GET /api/v1/health` reports warehouse readiness with HTTP 200 or 503.

~~~bash
curl --fail http://localhost:8080/api/v1/dashboard/summary
curl --fail 'http://localhost:8080/api/v1/analytics/hourly-demand?month=2024-03'
curl --fail 'http://localhost:8080/api/v1/trips?page=0&size=5'
~~~

Validation errors use HTTP 400. Unexpected server errors use a generic problem response. Production Pages assets publish only the OpenAPI schemas for row-level trip endpoints.
