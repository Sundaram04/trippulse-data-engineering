#!/usr/bin/env bash
# Fail and clear one fixture run in the named isolated project.
source "${BASH_SOURCE[0]%/*}/../../scripts/operations/common.sh"
[[ ${COMPOSE_PROJECT_NAME:-} == trippulse-platform-* && -n ${TRIPPULSE_RUNTIME_DIR:-} ]] ||
    usage_error 'Use a disposable trippulse-platform-* project with its own runtime directory.'
(( $# == 0 )) || usage_error "Usage: $0"
need curl python3 date sleep
docker_ready
dag=nyc_taxi_monthly_etl
now=$(date -u +%s)
# Historical-only mode gives the DAG a 2024 end date. A run with a later
# logical date can succeed with zero scheduled tasks.
start=$(date -u -d 2024-02-01 +%s)
logical=$(date -u -d "@$((start + now % 8640000))" +%Y-%m-%dT%H:%M:%S+00:00)
run=manual__ops-drill-$now
prom=$(http_base prometheus 9090 9090)

restore_source() {
    compose exec -T airflow sh -ec '
        test "$TRIPPULSE_FIXTURE_DIR" = /opt/trippulse/work/incident-fixtures
        cd "$TRIPPULSE_FIXTURE_DIR"
        if test -f yellow_tripdata_2024-01.parquet.ops-drill; then
            mv yellow_tripdata_2024-01.parquet.ops-drill yellow_tripdata_2024-01.parquet
        fi
    '
}

wait_for() {
    local duration=$1
    shift
    local attempts=$((duration / 4 + 1))
    until "$@"; do
        if (( --attempts == 0 )); then printf 'Timed out polling: %s\n' "$*" >&2; return 1; fi
        sleep 4
    done
}

run_state() {
    local value
    value=$(compose exec -T postgres psql -X -U trippulse -d airflow -tAc \
        "SELECT state FROM dag_run WHERE dag_id = '$dag' AND run_id = '$run'")
    [[ ${value%$'\r'} == "$1" ]]
}

check_metric() {
    local response
    response=$(curl -fsS --max-time 5 -G --data-urlencode "query=$1" "$prom/api/v1/query") || return 1
    python3 -c 'import json,sys; sys.exit(not json.load(sys.stdin)["data"]["result"])' <<< "$response"
}

compose exec -T airflow sh -ec '
    test "$TRIPPULSE_FIXTURE_DIR" = /opt/trippulse/work/incident-fixtures
    test ! -e "$TRIPPULSE_FIXTURE_DIR/yellow_tripdata_2024-01.parquet.ops-drill"
    python -m etl fixtures --output "$TRIPPULSE_FIXTURE_DIR"
    cd "$TRIPPULSE_FIXTURE_DIR"
    mv yellow_tripdata_2024-01.parquet yellow_tripdata_2024-01.parquet.ops-drill
'
trap 'restore_source || :' EXIT
compose exec -T airflow airflow dags trigger "$dag" --run-id "$run" --logical-date "$logical" \
    --conf '{"month":"2024-01","sample_size":12}' >/dev/null
wait_for 480 run_state failed
compose exec -T airflow python -c '
import os, sys
from pathlib import Path
attempts = Path(os.environ["AIRFLOW_HOME"], "logs", "dag_id=nyc_taxi_monthly_etl",
                f"run_id={sys.argv[1]}", "task_id=check_source_availability").glob("attempt=*.log")
assert any("FileNotFoundError" in line and "yellow_tripdata_2024-01.parquet" in line
           for attempt in attempts for line in attempt.read_text().splitlines()), "Missing fixture failure not recorded"
' "$run"
wait_for 120 check_metric 'ALERTS{alertname="AirflowPipelineFailure",alertstate="firing"}'
echo "PASS Airflow fixture task failed and alerted ($run)"

restore_source
trap - EXIT
compose exec -T airflow airflow tasks clear "$dag" --start-date "$logical" --end-date "$logical" \
    --task-regex '^check_source_availability$' --downstream --yes
wait_for 480 run_state success
wait_for 70 check_metric 'trippulse_airflow_tasks{state="success"} == 15'
wait_for 70 check_metric 'trippulse_airflow_tasks{state="failed"} == 0'
wait_for 70 check_metric 'trippulse_airflow_last_success_timestamp_seconds > 0'
wait_for 70 check_metric 'absent(ALERTS{alertname="AirflowPipelineFailure",alertstate="firing"})'
echo 'PASS the same Airflow run recovered, exported 15 successful tasks, and resolved the alert'
