#!/usr/bin/env bash
source "${BASH_SOURCE[0]%/*}/../operations/common.sh"
(( $# == 0 )) || usage_error "Usage: $0"
need date uname mkdir mktemp mv grep
dir=$LOG_ROOT/health-reports
mkdir -p -- "$dir"
tmp=$(mktemp "$dir/.health-XXXXXXXX")
trap 'rm -f -- "$tmp"' EXIT
out="$dir/health-$(date -u +%Y%m%dT%H%M%SZ)-${tmp##*-}.txt"

{
    printf 'TripPulse health report | %s\n' "$(date -u +%FT%TZ)"
    printf 'Host: %s | Kernel: %s\n\n' "$(uname -n)" "$(uname -sr)"
    for check in system_health_check service_health_check application_health_check; do
        printf '\n[%s]\n' "$check"
        "$ROOT/scripts/monitoring/$check.sh" || worsen "$?"
    done
    printf '\n[Detected failures]\n'
    failures=$(grep -E '(WARN |CRITICAL |UNKNOWN |UNAVAILABLE |UNHEALTHY |STARTING )' "$tmp" || :)
    printf '%s\n' "${failures:-None}"
    case "$RESULT" in
        0) label=HEALTHY ;;
        1) label=WARNING ;;
        2) label=CRITICAL ;;
        *) label=UNKNOWN ;;
    esac
    printf '\nOverall status: %s (exit %s)\n' "$label" "$RESULT"
} >> "$tmp" 2>&1
mv -- "$tmp" "$out"
trap - EXIT
printf '%s\n' "$out"
exit "$RESULT"
