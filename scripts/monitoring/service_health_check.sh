#!/usr/bin/env bash
source "${BASH_SOURCE[0]%/*}/../operations/common.sh"
(( $# == 0 )) || usage_error "Usage: $0"
open_log health-checks services
docker_ready
for service in postgres airflow backend prometheus grafana; do
    if ! cid=$(compose ps --all --quiet "$service" 2>/dev/null); then
        log "UNKNOWN $service (Compose inspection failed)"
        worsen 3
        continue
    fi
    state=0
    container_status "$service" "$cid" || state=$?
    worsen "$state"
    if [[ $service == airflow && $state != 3 && -n $cid ]]; then
        if details=$(compose exec -T airflow python -c '
from monitoring.airflow_exporter import component_health
import sys
health = component_health()
print(" ".join(f"{name}={value}" for name, value in health.items()))
sys.exit(0 if all(health.values()) else 2)
' 2>/dev/null); then
            log "OK Airflow $details"
        elif [[ -n $details ]]; then
            log "UNHEALTHY Airflow $details"
            worsen 2
        else
            log 'UNAVAILABLE Airflow scheduler and API server component check'
            worsen 2
        fi
    fi
done
exit "$RESULT"
