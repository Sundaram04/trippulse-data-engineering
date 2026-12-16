#!/usr/bin/env bash
source "${BASH_SOURCE[0]%/*}/common.sh"
(( $# == 0 )) || usage_error "Usage: $0"
open_log scripts lifecycle
docker_ready
if compose stop --timeout 30; then
    log 'OK Compose stopped gracefully; containers and data volumes retained'
else
    log 'CRITICAL Compose stop failed'
    exit 2
fi
