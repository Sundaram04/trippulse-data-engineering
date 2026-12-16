#!/usr/bin/env bash
set -euo pipefail
ROOT=$(cd "${BASH_SOURCE[0]%/*}/../.." && pwd)
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
export TRIPPULSE_LOG_DIR="$temp/logs" TRIPPULSE_PROC_ROOT="$temp/proc"
export MOCK_DIR="$temp" MOCK_DISK=12 MOCK_CPU_IDLE=80 MOCK_DOCKER=good
mkdir "$temp/bin" "$temp/proc"
export PATH="$temp/bin:$PATH"
printf 'MemTotal: 1000 kB\nMemAvailable: 800 kB\n' > "$temp/proc/meminfo"
printf '0.01 0.04 0.00 1/2 15\n' > "$temp/proc/loadavg"
printf '320.01 12.22\n' > "$temp/proc/uptime"
printf 'cpu  10 0 10 80 0 0 0 0\n' > "$temp/proc/stat"
cat > "$temp/bin/sleep" <<'EOF'
#!/bin/bash
idle=$((80 + MOCK_CPU_IDLE))
printf 'cpu  %d 0 10 %d 0 0 0 0\n' "$((110-MOCK_CPU_IDLE))" "$idle" > "$MOCK_DIR/proc/stat"
EOF
cat > "$temp/bin/df" <<'EOF'
#!/bin/bash
printf 'Use%% Available\n%s%% 2000\n' "$MOCK_DISK"
EOF
cat > "$temp/bin/ps" <<'EOF'
#!/bin/bash
printf 'R bash\nS postgres\n'
EOF
cat > "$temp/bin/docker" <<'EOF'
#!/bin/bash
case "$1" in
    info) echo 29 ;;
    inspect)
        if [[ $MOCK_DOCKER == unhealthy && ${*: -1} == backend ]]; then
            echo 'running unhealthy 2026-12-16T00:00:00Z 0'
        else
            echo 'running healthy 2026-12-16T00:00:00Z 0'
        fi ;;
    compose)
        shift
        case " $* " in
            *' ps '*)
                if [[ $MOCK_DOCKER != missing || ${*: -1} != backend ]]; then
                    echo "${*: -1}"
                fi ;;
            *' port '*) echo '127.0.0.1:1234' ;;
            *' exec '*) echo 'api_server=1 scheduler=1' ;;
        esac ;;
esac
EOF
cat > "$temp/bin/curl" <<'EOF'
#!/bin/bash
if [[ ${*: -1} == */api/v2/monitor/health ]]; then
    printf '%s' '{"scheduler":{"status":"healthy"},"metadatabase":{"status":"healthy"},"dag_processor":{"status":"healthy"}}200'
else
    printf '%s' '200'
fi
EOF
chmod +x "$temp/bin/"*
run() {
    local expected=$1 script=$2 status=0
    shift 2
    printf 'cpu  10 0 10 80 0 0 0 0\n' > "$temp/proc/stat"
    "$ROOT/scripts/monitoring/$script.sh" "$@" > "$temp/result" 2>&1 || status=$?
    if (( status != expected )); then cat "$temp/result"; echo "$script expected $expected got $status"; exit 1; fi
    echo "PASS $script exit=$status"
}

run 0 system_health_check
MOCK_CPU_IDLE=10 TRIPPULSE_CPU_WARN=80 TRIPPULSE_CPU_CRIT=95 run 1 system_health_check
grep -q 'WARN CPU 90%' "$temp/result"
MOCK_DISK=85 run 1 disk_monitor "$temp"
grep -q 'WARN disk 85%' "$temp/result"
MOCK_DISK=95 run 2 disk_monitor
run 64 disk_monitor one two
TRIPPULSE_DISK_WARN=91 TRIPPULSE_DISK_CRIT=90 run 64 disk_monitor
status=0
PATH=/nonexistent /bin/bash "$ROOT/scripts/monitoring/disk_monitor.sh" > "$temp/result" 2>&1 || status=$?
[[ $status == 3 ]]
grep -q 'missing command: df' "$temp/result"
echo 'PASS missing dependency exit=3'
run 0 service_health_check
MOCK_DOCKER=missing run 2 service_health_check
grep -q 'UNAVAILABLE backend' "$temp/result"
MOCK_DOCKER=unhealthy run 2 service_health_check
grep -q 'UNHEALTHY backend' "$temp/result"
run 0 application_health_check
TRIPPULSE_HEALTH_TIMEOUT=bad run 64 application_health_check
run 0 generate_health_report
report=$(<"$temp/result")
grep -q 'Overall status: HEALTHY' "$report"
[[ $(stat -c %a "$report") == 600 ]]
MOCK_DISK=95 run 2 generate_health_report
report=$(<"$temp/result")
[[ $(grep -c 'CRITICAL disk' "$report") == 2 ]]
grep -q 'Overall status: CRITICAL' "$report"
