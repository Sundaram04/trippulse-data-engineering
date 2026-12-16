#!/usr/bin/env bash
source "${BASH_SOURCE[0]%/*}/common.sh"
(( $# == 0 )) || usage_error "Usage: $0"
wait=${TRIPPULSE_WAIT_TIMEOUT:-240}
if ! num "$wait" || (( wait < 1 )); then usage_error 'Set a positive TRIPPULSE_WAIT_TIMEOUT.'; fi
open_log scripts lifecycle
docker_ready
if ! compose config --quiet 2>/dev/null; then
    log 'INVALID Compose configuration. Generate .env and set the required credentials and valid ports.'
    exit 64
fi
# Inspect only whether Grafana has the setting. Never print rendered Compose
# YAML/JSON because it includes local credentials.
need python3
if ! compose config --format json | python3 -c '
import json, sys
config = json.load(sys.stdin)
sys.exit(0 if config["services"]["grafana"]["environment"]["GF_SECURITY_ADMIN_PASSWORD"] else 1)
'; then
    log 'INVALID Grafana password missing. Run python scripts/init_env.py --add-monitoring for an existing .env.'
    exit 64
fi
if compose up -d --build --wait --wait-timeout "$wait"; then
    log 'OK Compose started and reported healthy long-running services'
else
    log 'CRITICAL Compose start or readiness wait failed'
    compose ps -a || :
    exit 2
fi
"$ROOT/scripts/operations/platform_status.sh"
