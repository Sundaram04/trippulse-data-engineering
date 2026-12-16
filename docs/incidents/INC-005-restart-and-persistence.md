# INC-005 · Container restart and persistence

**Scenario and cause.** Send TERM internally to the disposable Nginx PID 1 to exercise the engine restart policy. Then restart PostgreSQL gracefully and compare a warehouse count and named volume.

```bash
cid=$(docker compose ps -q frontend)
docker inspect -f '{{.RestartCount}} {{.State.Status}}' "$cid"
docker compose exec -T frontend sh -c 'kill -TERM 1'
docker inspect -f '{{.RestartCount}} {{.State.Status}}' "$cid"
docker compose logs --tail 25 frontend
curl -fsS --retry 20 --retry-delay 2 --retry-all-errors "http://127.0.0.1:$TRIPPULSE_WEB_PORT/" >/dev/null

docker compose exec -T postgres psql -X -U trippulse -d trippulse -tAc 'SELECT count(*) FROM warehouse.fact_trips'
docker inspect -f '{{range .Mounts}}{{.Name}} {{end}}' "$(docker compose ps -q postgres)"
bash scripts/operations/restart_service.sh postgres
docker compose exec -T postgres psql -X -U trippulse -d trippulse -tAc 'SELECT count(*) FROM warehouse.fact_trips'
docker inspect -f '{{range .Mounts}}{{.Name}} {{end}}' "$(docker compose ps -q postgres)"
```

Allow a few seconds for the restart counter to increase. The Nginx health check and HTTP endpoint should recover. The PostgreSQL count and volume should match before and after. For stronger evidence, run INC-003 to success first so the table contains fixture data. Inspect logs during restart loops before changing limits or policies, and verify that database paths stay mounted on named volumes.
