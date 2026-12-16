#!/usr/bin/env bash
# Run only against a prepared disposable fixture project.
source "${BASH_SOURCE[0]%/*}/../../scripts/operations/common.sh"
[[ ${COMPOSE_PROJECT_NAME:-} == trippulse-platform-* && -n ${TRIPPULSE_RUNTIME_DIR:-} ]] ||
    usage_error 'Set a disposable COMPOSE_PROJECT_NAME with prefix trippulse-platform- and a separate TRIPPULSE_RUNTIME_DIR.'
(( $# == 0 )) || usage_error "Usage: $0"
need python3 curl
docker_ready
prom=$(http_base prometheus 9090 9090)
grafana=$(http_base grafana 3000 3000)
alertmanager=$(http_base alertmanager 9093 9093)
api=$(http_base backend 8080 8080)
mkdir -p -- "$TRIPPULSE_RUNTIME_DIR"

wait_for() {
    local duration=$1
    shift
    local attempts=$((duration / 3 + 1))
    until "$@"; do
        if (( --attempts == 0 )); then printf 'Timed out polling: %s\n' "$*" >&2; return 1; fi
        sleep 3
    done
}

query() {
    local response
    response=$(curl -fsS --max-time 5 -G --data-urlencode "query=$1" "$prom/api/v1/query") || return 1
    python3 -c 'import json,sys; d=json.load(sys.stdin); sys.exit(not d["data"]["result"])' <<< "$response"
}

alert_firing() { query "ALERTS{alertname=\"$1\",alertstate=\"firing\"}"; }
alert_cleared() { query "absent(ALERTS{alertname=\"$1\",alertstate=\"firing\"})"; }
alert_delivered() {
    local response
    response=$(curl -fsS --max-time 5 -G --data-urlencode "filter=alertname=$1" "$alertmanager/api/v2/alerts") || return 1
    python3 -c 'import json,sys; sys.exit(not any(x["labels"]["alertname"] == sys.argv[1] for x in json.load(sys.stdin)))' "$1" <<< "$response"
}

recover_airflow() {
    # Standalone can keep its API process when the scheduler/DAG processor exit.
    # Give components a chance to recover before restarting the standalone group.
    if ! wait_for 30 query 'sum(trippulse_airflow_component_healthy) == 4'; then
        "$ROOT/scripts/operations/restart_service.sh" airflow
        wait_for 90 query 'sum(trippulse_airflow_component_healthy) == 4'
    fi
}

compose exec -T prometheus promtool check config /etc/prometheus/prometheus.yml
compose exec -T prometheus promtool test rules /etc/prometheus/alerts.test.yml
compose exec -T alertmanager amtool check-config /etc/alertmanager/alertmanager.yml
wait_for 70 query 'count(up == 1) == 10'
wait_for 70 query 'sum(probe_success) == 3'
wait_for 70 query 'pg_up == 1'
wait_for 70 query 'trippulse_airflow_metadata_up == 1'
wait_for 70 query 'sum(trippulse_airflow_component_healthy) == 4'
wait_for 70 query 'node_memory_MemAvailable_bytes > 0'
compose exec -T airflow python -c '
import json, os, stat
from pathlib import Path
store = Path(os.environ["AIRFLOW__CORE__SIMPLE_AUTH_MANAGER_PASSWORDS_FILE"])
assert stat.S_IMODE(store.stat().st_mode) == 0o600
assert json.loads(store.read_text())["admin"]
'
compose logs --no-color airflow | python3 -c '
import re, sys
assert not any(re.search(r"Password for user .+?: ", line) for line in sys.stdin)
'
curl -fsS "$api/api/v1/health" >/dev/null
curl -fsS "$api/api/v1/pipeline/data-quality" >/dev/null
code=$(curl -s -o /dev/null -w '%{http_code}' "$api/actuator/prometheus")
[[ $code == 404 ]]
wait_for 70 query 'count(jvm_memory_used_bytes) > 0'
wait_for 70 query 'count(http_server_requests_seconds_bucket) > 0'
compose config --format json | python3 "$ROOT/tests/operations/verify_grafana.py" "$grafana"

# Keep recovery automatic on assertion failure and leave the project running.
trap 'compose start postgres backend >/dev/null 2>&1 || :' EXIT
compose stop postgres
wait_for 120 alert_firing PostgreSQLUnavailable
compose logs --tail 15 postgres >/dev/null
compose start postgres
wait_for 90 query 'pg_up == 1'
wait_for 90 alert_cleared PostgreSQLUnavailable
wait_for 90 curl -fsS "$api/api/v1/health"
recover_airflow

compose stop backend
wait_for 120 alert_firing SpringBootUnavailable
wait_for 60 alert_delivered SpringBootUnavailable
compose start backend
wait_for 90 curl -fsS "$api/api/v1/health"
wait_for 90 alert_cleared SpringBootUnavailable
trap - EXIT

# An internal TERM exercises the engine restart policy. A Compose stop suppresses it.
frontend=$(compose ps -q frontend)
before=$(docker inspect -f '{{.RestartCount}}' "$frontend")
compose exec -T frontend sh -c 'kill -TERM 1' || :
restarted() {
    local count
    count=$(docker inspect -f '{{.RestartCount}}' "$frontend")
    (( count > before ))
}
wait_for 60 restarted
wait_for 90 query 'probe_success{service="frontend"} == 1'

fact_count() {
    compose exec -T postgres psql -X -U trippulse -d trippulse -tAc 'SELECT count(*) FROM warehouse.fact_trips'
}
original=$(fact_count)
[[ ${original%$'\r'} =~ ^[1-9][0-9]*$ ]]
volume=$(docker inspect -f '{{range .Mounts}}{{if eq .Destination "/var/lib/postgresql/data"}}{{.Name}}{{end}}{{end}}' "$(compose ps -q postgres)")
[[ $volume == "${COMPOSE_PROJECT_NAME}_postgres_data" ]]
"$ROOT/scripts/operations/restart_service.sh" postgres
[[ $(fact_count) == "$original" ]]
recover_airflow
backup=$("$ROOT/scripts/operations/backup_postgres.sh" "$TRIPPULSE_RUNTIME_DIR/backups" | tail -n1)
restore_output=$("$ROOT/scripts/operations/verify_backup.sh" "$backup") || {
    printf '%s\n' "$restore_output"
    exit 2
}
printf '%s\n' "$restore_output"
read -r restored_count <<< "$restore_output"
[[ ${restored_count%$'\r'} == "${original%$'\r'}" ]]
printf 'deliberate corruption\n' >> "$backup"
status=0
"$ROOT/scripts/operations/verify_backup.sh" "$backup" || status=$?
[[ $status == 2 ]]
rm -- "$backup" "$backup.sha256"
"$ROOT/scripts/monitoring/application_health_check.sh"
"$ROOT/scripts/monitoring/service_health_check.sh"
echo 'PASS Compose startup, live acquisition, alert delivery/recovery, restart, volume, and archive checks'
