# TripPulse Warehouse API

The Java 21 service reads the migrated PostgreSQL warehouse. Trip pickup and drop-off timestamps are NYC local wall times without offsets. Execution timestamps are UTC. Dollar amounts and demand counts refer to the processed sample.

## Run and test

Run the service through the repository’s Docker Compose stack, or set `SPRING_DATASOURCE_URL`, `SPRING_DATASOURCE_USERNAME`, and `SPRING_DATASOURCE_PASSWORD` for an existing migrated warehouse. The JDBC URL has the form `jdbc:postgresql://127.0.0.1:5432/trippulse`. Use a PostgreSQL role with read access to the reporting schemas. The application binds to `127.0.0.1:8080` by default when run directly. Set `SERVER_ADDRESS` and `SERVER_PORT` to override it.

```sh
mvn -B -ntp -f backend/pom.xml clean verify
java -jar backend/target/trippulse-api.jar
```

`verify` runs the JUnit/Mockito/MockMvc suite and starts an isolated PostgreSQL Testcontainer. The integration suite applies the real warehouse migrations, loads three trips and four audit attempts, and checks the running application's HTTP payloads and contracts. Run `mvn -B -ntp -f backend/pom.xml test` for the unit tests. To run integration tests against an existing PostgreSQL server, supply `TRIPPULSE_TEST_DATASOURCE_URL`, `TRIPPULSE_TEST_DATASOURCE_USERNAME`, and `TRIPPULSE_TEST_DATASOURCE_PASSWORD` for an **empty disposable test database**. The test suite creates schemas and writes fixture records there. JaCoCo writes HTML and XML reports to `backend/target/site/jacoco/`.

Open [Swagger UI](http://localhost:8080/swagger-ui.html) to interact with the running service. The [OpenAPI document](http://localhost:8080/v3/api-docs) includes parameter validation and response schemas.

## Endpoints

All endpoints are GET requests under `/api/v1`.

- `/dashboard/summary` reports sample accounting from the latest successful attempt for each month, the fact row count, averages, and pickup demand leaders. Data quality percentage is accepted sample rows divided by inputs.
- `/trips` pages trip rows with optional `month`, `pickupZoneId`, `dropoffZoneId`, `paymentTypeId`, and `hour` filters. All filters combine with AND. Sort by `id`, `pickupAt`, `dropoffAt`, `fareAmount`, `distanceMiles`, or `durationSeconds` with `direction=asc` or `desc`. The default is `pickupAt` descending. The trip ID breaks ties.
- `/trips/{id}` returns a trip by its warehouse ID. Missing IDs return HTTP 404.
- `/analytics/hourly-demand` returns 24 local-hour totals, including zero-count hours.
- `/analytics/monthly-demand` returns trip totals by month in chronological order.
- `/analytics/top-zones` ranks pickup zones. The default `limit` is 10, with a maximum of 100.
- `/analytics/peak-hours` ranks local hours with recorded pickup demand. The default `limit` is 5, with a maximum of 24.
- `/analytics/fares` returns monthly sampled average fare, total fare, and total recorded amount including signed adjustments.
- `/analytics/payment-types` returns counts by recorded payment type.
- `/analytics/routes` ranks pickup and drop-off zone pairs. The default `limit` is 10, with a maximum of 100.
- `/analytics/boroughs` returns trip counts grouped by pickup borough.
- `/pipeline/batches` pages the most recent attempt per month, including failed or running attempts.
- `/pipeline/data-quality` returns aggregate metrics from the latest successful run per month.
- `/pipeline/execution-history` pages every attempt, newest first. Filter by one of `RUNNING`, `SUCCEEDED`, or `FAILED` using `status`.
- `/health` checks warehouse connectivity and reports HTTP 200 when ready or HTTP 503 when unavailable.

All pipeline endpoints and all non-trend analytics endpoints accept the optional `month` parameter in `YYYY-MM` form. Pages return `items`, `page`, `size`, `totalElements`, and `totalPages`. The first page is zero. Page size defaults to 20 and accepts 1 to 100. Invalid parameters return HTTP 400 with a Problem Details response.

```sh
curl "http://127.0.0.1:8080/api/v1/trips?month=2024-01&pickupZoneId=161&hour=17&size=5"
curl "http://127.0.0.1:8080/api/v1/analytics/top-zones?month=2024-01&limit=5"
```

The service emits structured ECS JSON logs with route, status, elapsed time, and an `X-Request-Id` response header for correlation. The hosted portfolio exposes a recorded aggregate API demonstration. Trip-level requests use the private local service.
