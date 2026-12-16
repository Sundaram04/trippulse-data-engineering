#!/usr/bin/env bash
source "${BASH_SOURCE[0]%/*}/../operations/common.sh"
(( $# == 0 )) || usage_error "Usage: $0"
timeout=${TRIPPULSE_HEALTH_TIMEOUT:-8}
if ! num "$timeout" || (( timeout < 1 || timeout > 300 )); then
    usage_error "TRIPPULSE_HEALTH_TIMEOUT must be an integer from 1 to 300."
fi
need curl python3 timeout
open_log health-checks applications

probe() {
    local service=$1 origin=$2 body code
    if ! body=$(curl --disable --silent --max-time "$timeout" --proto '=http,https' -o -         --write-out '%{http_code}' -- "$origin" 2>/dev/null); then
        log "UNAVAILABLE $service (transport error or timeout)"
        worsen 2
        return
    fi
    code=${body: -3}
    if [[ $code != 2[0-9][0-9] ]]; then
        log "UNHEALTHY $service (HTTP $code)"
        worsen 2
        return
    fi
    if [[ $service == Airflow ]] && ! python3 -c '
import json, sys
try:
    body = json.load(sys.stdin)
    keys = ("scheduler", "metadatabase", "dag_processor")
    sys.exit(0 if all((body.get(k) or {}).get("status") == "healthy" for k in keys) else 1)
except (ValueError, AttributeError):
    sys.exit(1)
' <<< "${body:0:-3}"; then
        log "UNHEALTHY Airflow (scheduler, metadata or DAG processor JSON status)"
        worsen 2
        return
    fi
    log "OK $service (HTTP $code)"
}
probe Spring "${TRIPPULSE_API_HEALTH_URL:-$(http_base backend 8080 8080)/api/v1/health}"
probe Prometheus "${TRIPPULSE_PROMETHEUS_HEALTH_URL:-$(http_base prometheus 9090 9090)/-/healthy}"
probe Grafana "${TRIPPULSE_GRAFANA_HEALTH_URL:-$(http_base grafana 3000 3000)/api/health}"
probe Airflow "${TRIPPULSE_AIRFLOW_HEALTH_URL:-$(http_base airflow 8080 8088)/api/v2/monitor/health}"

if ! command -v docker >/dev/null; then
    log 'UNKNOWN PostgreSQL connectivity requires Docker'
    worsen 3
elif timeout "$timeout" docker compose --project-directory "$ROOT" exec -T postgres     sh -ec 'PGPASSWORD="$POSTGRES_PASSWORD" PGCONNECT_TIMEOUT=3 psql -X -w -h 127.0.0.1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc "SELECT 1"'     >/dev/null 2>&1; then
    log 'OK PostgreSQL (authenticated query succeeded)'
else
    log 'UNAVAILABLE PostgreSQL (authenticated query failed or timed out)'
    worsen 2
fi
exit "$RESULT"
