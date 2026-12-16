#!/usr/bin/env bash
source "${BASH_SOURCE[0]%/*}/../operations/common.sh"
(( $# <= 1 )) || usage_error "Usage: $0 [filesystem-path]"
[[ ${1:-} != -* ]] || usage_error "Usage: $0 [filesystem-path]"
path=${1:-${TRIPPULSE_DISK_PATH:-$ROOT}}
warning=${TRIPPULSE_DISK_WARN:-80}
critical=${TRIPPULSE_DISK_CRIT:-90}
thresholds "$warning" "$critical"
need df awk
open_log health-checks disk
if ! reading=$(LC_ALL=C df -k --output=pcent,avail -- "$path" 2>/dev/null | awk 'NR==2 {gsub(/%/, "", $1); print $1, $2}'); then
    log 'UNKNOWN disk usage unavailable for the requested path'
    exit 3
fi
read -r used available <<< "$reading"
if [[ ! $used =~ ^[0-9]+$ || ! $available =~ ^[0-9]+$ ]]; then
    log 'UNKNOWN disk output could not be parsed'
    exit 3
fi
percent "disk" "$used" "$warning" "$critical" "available_KiB=$available"
exit "$RESULT"
