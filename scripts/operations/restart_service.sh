#!/usr/bin/env bash
source "${BASH_SOURCE[0]%/*}/common.sh"
(( $# == 1 )) && [[ $1 =~ ^[a-z][a-z0-9-]*$ && $1 != migrate ]] ||
    usage_error "Usage: $0 SERVICE (long-running Compose service)"
wait=${TRIPPULSE_WAIT_TIMEOUT:-240}
if ! num "$wait" || (( wait < 1 )); then usage_error 'Set a positive TRIPPULSE_WAIT_TIMEOUT.'; fi
service=$1
open_log scripts lifecycle
docker_ready
need grep sleep
if ! compose config --services | grep -Fx -- "$service" >/dev/null; then
    usage_error "Unknown Compose service: $service"
fi
if ! compose restart --timeout 30 "$service"; then
    log "CRITICAL restart failed for $service"
    exit 2
fi
deadline=$((SECONDS + wait))
while (( SECONDS < deadline )); do
    cid=$(compose ps --all --quiet "$service")
    if [[ -n $cid ]] && state=$(docker inspect --format '{{if .State.Health}}{{.State.Health.Status}}{{else}}{{.State.Status}}{{end}}' "$cid"); then
        case "$state" in
            healthy) log "OK $service restarted and is healthy"; exit 0 ;;
            running)
                # Services without a Docker health check can still be checked on the Compose network.
                case "$service" in
                    airflow-exporter) endpoint=http://airflow-exporter:9118/metrics ;;
                    postgres-exporter) endpoint=http://postgres-exporter:9187/metrics ;;
                    node-exporter) endpoint=http://node-exporter:9100/metrics ;;
                    blackbox-exporter) endpoint=http://blackbox-exporter:9115/metrics ;;
                    *) endpoint= ;;
                esac
                if [[ -n $endpoint ]] && compose exec -T prometheus wget -qO /dev/null "$endpoint"; then
                    log "OK $service restarted and its metrics endpoint responds"
                    exit 0
                fi ;;
        esac
    fi
    sleep 2
done
log "CRITICAL $service did not recover within ${wait}s"
exit 2
