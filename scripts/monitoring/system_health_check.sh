#!/usr/bin/env bash
source "${BASH_SOURCE[0]%/*}/../operations/common.sh"
(( $# == 0 )) || usage_error "Usage: $0"
need awk sleep ps
open_log health-checks system
proc=${TRIPPULSE_PROC_ROOT:-/proc}
cpu_warn=${TRIPPULSE_CPU_WARN:-80}
cpu_crit=${TRIPPULSE_CPU_CRIT:-95}
mem_warn=${TRIPPULSE_MEMORY_WARN:-80}
mem_crit=${TRIPPULSE_MEMORY_CRIT:-95}
thresholds "$cpu_warn" "$cpu_crit"
thresholds "$mem_warn" "$mem_crit"

# Linux CPU fields already include guest time in user/nice.
cpu_sample() {
    awk '/^cpu / { print $2+$3+$4+$5+$6+$7+$8+$9, $5+$6; exit }' OFMT='%.0f' "$proc/stat"
}
if first=$(cpu_sample 2>/dev/null) && sleep 1 && second=$(cpu_sample 2>/dev/null) &&
    read -r total_a idle_a <<< "$first" && read -r total_b idle_b <<< "$second" &&
    [[ $total_a =~ ^[0-9]+$ && $total_b =~ ^[0-9]+$ && $idle_a =~ ^[0-9]+$ && $idle_b =~ ^[0-9]+$ ]] &&
    (( total_b > total_a && idle_b >= idle_a && idle_b-idle_a <= total_b-total_a )); then
    percent CPU "$(( 100 * (total_b-total_a-idle_b+idle_a) / (total_b-total_a) ))" "$cpu_warn" "$cpu_crit"
else
    log 'UNKNOWN CPU utilization unavailable from /proc/stat'
    worsen 3
fi

if memory=$(awk '/^MemTotal:/ {t=$2} /^MemAvailable:/ {a=$2; found=1}
    END {if (t && found) print int(100*(t-a)/t); else exit 1}' "$proc/meminfo" 2>/dev/null) &&
    [[ $memory =~ ^[0-9]+$ ]]; then
    percent memory "$memory" "$mem_warn" "$mem_crit"
else
    log 'UNKNOWN memory utilization unavailable from /proc/meminfo'
    worsen 3
fi

if [[ -r $proc/loadavg && -r $proc/uptime ]]; then
    read -r load1 load5 load15 _ < "$proc/loadavg"
    read -r uptime _ < "$proc/uptime"
    log "INFO load_average=$load1,$load5,$load15 uptime_seconds=${uptime%.*}"
else
    log 'UNKNOWN load average or uptime unavailable'
    worsen 3
fi
if processes=$(LC_ALL=C ps -eo stat=,comm= --sort=-pcpu 2>/dev/null |
    awk '{if ($1 ~ /^R/) running++; if (NR <= 5) top=top (NR==1 ? "" : ",") $2} END {print "processes=" NR, "running=" running+0, "top_cpu_commands=" top}'); then
    log "INFO $processes"
else
    log 'UNKNOWN process information unavailable'
    worsen 3
fi
"$ROOT/scripts/monitoring/disk_monitor.sh" || worsen "$?"
exit "$RESULT"
