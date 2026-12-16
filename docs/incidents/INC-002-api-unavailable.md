# INC-002 · Spring Boot API unavailable

**Scenario and cause.** Manual Compose stop in the isolated fixture stack removes the API listener and makes the Spring metrics target fail. The warehouse remains available.

```bash
docker compose stop backend
docker compose ps -a backend postgres
docker compose logs --tail 30 backend
curl -i "http://127.0.0.1:$TRIPPULSE_API_PORT/api/v1/health"
curl -fsS -G --data-urlencode 'query=probe_success{service="backend"}' "http://127.0.0.1:$TRIPPULSE_PROMETHEUS_PORT/api/v1/query"
```

Expect probe 0 and `SpringBootUnavailable` after its one-minute hold. Verify receipt at `http://127.0.0.1:$TRIPPULSE_ALERTMANAGER_PORT`. The shutdown log confirms intentional termination rather than a database failure.

```bash
docker compose start backend
curl -fsS --retry 20 --retry-delay 3 --retry-all-errors "http://127.0.0.1:$TRIPPULSE_API_PORT/api/v1/health"
curl -fsS "http://127.0.0.1:$TRIPPULSE_API_PORT/api/v1/trips?page=0&size=1"
```

Confirm the HTTP probe and Spring scrape return to 1, then check the alert resolves. Prevent avoidable outages with health-verified restarts and console status checks before maintenance.
