#!/usr/bin/env bash
# Shared exit codes, log helpers, and Compose context for operations scripts.
set -euo pipefail
umask 077

ROOT=$(cd -- "${BASH_SOURCE[0]%/*}/../.." && pwd -P)
LOG_ROOT=${TRIPPULSE_LOG_DIR:-$ROOT/logs}
RESULT=0

usage_error() { printf '%s\n' "$*" >&2; exit 64; }
need() {
    local command
    for command in "$@"; do
        command -v "$command" >/dev/null || {
            printf 'UNKNOWN missing command: %s\n' "$command" >&2
            exit 3
        }
    done
}

compose() { docker compose --project-directory "$ROOT" --profile monitoring "$@"; }

worsen() {
    if (( $1 == 2 || (RESULT != 2 && $1 > RESULT) )); then RESULT=$1; fi
}

open_log() {
    need mkdir date touch chmod
    local category=$1 name=$2
    mkdir -p -- "$LOG_ROOT/$category"
    LOG_FILE="$LOG_ROOT/$category/$name.log"
    touch -- "$LOG_FILE"
    chmod 600 -- "$LOG_FILE"
}

log() {
    local line
    printf -v line '%s %s' "$(date -u +%FT%TZ)" "$*"
    printf '%s\n' "$line"
    if [[ -n ${LOG_FILE:-} ]]; then printf '%s\n' "$line" >> "$LOG_FILE"; fi
}

num() { [[ $1 =~ ^(0|[1-9][0-9]{0,5})$ ]]; }

thresholds() {
    if ! num "$1" || ! num "$2" || (( $1 >= $2 || $2 > 100 )); then
        usage_error "Thresholds must be integers with 0 <= warning < critical <= 100."
    fi
}

percent() {
    local label=$1 actual=$2 warning=$3 critical=$4 detail=${5:-}
    if (( actual >= critical )); then
        log "CRITICAL $label ${actual}% (threshold ${critical}%) $detail"
        worsen 2
    elif (( actual >= warning )); then
        log "WARN $label ${actual}% (threshold ${warning}%) $detail"
        worsen 1
    else
        log "OK $label ${actual}% $detail"
    fi
}

docker_ready() {
    need docker
    docker info --format '{{.ServerVersion}}' >/dev/null 2>&1 ||
        { log 'UNKNOWN Docker engine is unavailable or access is denied'; exit 3; }
}

container_status() {
    local service=$1 cid=$2 details state health started restarts
    if [[ -z $cid ]]; then
        log "UNAVAILABLE $service (container missing)"
        return 2
    fi
    if ! details=$(docker inspect --format '{{.State.Status}} {{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}} {{.State.StartedAt}} {{.RestartCount}}' "$cid" 2>/dev/null); then
        log "UNKNOWN $service (container inspection failed)"
        return 3
    fi
    read -r state health started restarts <<< "$details"
    local start_epoch now_epoch suffix="started=$started restart_count=$restarts"
    if [[ $state != running ]]; then
        log "UNAVAILABLE $service ($state) $suffix"
        return 2
    fi
    if start_epoch=$(date -u -d "$started" +%s 2>/dev/null) && now_epoch=$(date -u +%s); then
        suffix+=" uptime_seconds=$((now_epoch - start_epoch))"
    fi
    case "$health" in
        unhealthy) log "UNHEALTHY $service $suffix"; return 2 ;;
        starting) log "STARTING $service $suffix"; return 1 ;;
        healthy|none) log "OK $service (health=$health) $suffix" ;;
        *) log "UNKNOWN $service (health=$health)"; return 3 ;;
    esac
}

http_base() {
    local service=$1 port=$2 fallback=$3 binding
    binding=$(compose port "$service" "$port" 2>/dev/null || :)
    if [[ -n $binding ]]; then fallback="${binding##*:}"; fi
    fallback=${fallback%$'\r'}
    printf 'http://127.0.0.1:%s' "$fallback"
}
