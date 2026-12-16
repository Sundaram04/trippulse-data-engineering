#!/usr/bin/env bash
source "${BASH_SOURCE[0]%/*}/common.sh"
(( $# == 0 )) || usage_error "Usage: $0"
open_log scripts status
docker_ready
services=$(compose config --services)
while IFS= read -r service; do
    cid=$(compose ps --all --quiet "$service")
    if [[ $service == migrate && -n $cid ]] &&
        [[ $(docker inspect --format '{{.State.Status}} {{.State.ExitCode}}' "$cid") == 'exited 0' ]]; then
        log 'OK migrate (one-shot completed)'
        continue
    fi
    container_status "$service" "$cid" || worsen "$?"
done <<< "$services"
log 'Local endpoints (published bindings)'
for spec in 'backend 8080' 'airflow 8080' 'frontend 8080' 'prometheus 9090' 'grafana 3000' 'alertmanager 9093'; do
    read -r service port <<< "$spec"
    if binding=$(compose port "$service" "$port" 2>/dev/null); then log "$service http://$binding"; fi
done
exit "$RESULT"
