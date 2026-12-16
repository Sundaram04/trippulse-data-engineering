#!/usr/bin/env bash
source "${BASH_SOURCE[0]%/*}/common.sh"
(( $# <= 1 )) && [[ ${1:-} != -* ]] || usage_error "Usage: $0 [backup-directory]"
dir=${1:-${TRIPPULSE_BACKUP_DIR:-$ROOT/backups}}
need mkdir mktemp sha256sum mv grep
open_log scripts backups
docker_ready
mkdir -p -- "$dir"
temp=$(mktemp "$dir/.trippulse-XXXXXXXX")
manifest=$temp.sha256
trap 'rm -f -- "$temp" "$manifest" "$temp.list"' EXIT
archive="$dir/trippulse-$(date -u +%Y%m%dT%H%M%SZ)-${temp##*-}.dump"
if ! compose exec -T postgres sh -ec '
    PGPASSWORD="$POSTGRES_PASSWORD" exec pg_dump --host=127.0.0.1 --username="$POSTGRES_USER"         --dbname="$POSTGRES_DB" --format=custom --compress=6 --no-password
' > "$temp" 2>/dev/null || [[ ! -s $temp ]]; then
    log 'CRITICAL pg_dump failed or returned an empty archive'
    exit 2
fi
if ! compose exec -T postgres pg_restore --list < "$temp" > "$temp.list" 2>/dev/null ||
    ! grep -q 'TABLE DATA warehouse fact_trips' "$temp.list"; then
    log 'CRITICAL archive table of contents lacks the TripPulse fact table'
    exit 2
fi
sum=$(sha256sum < "$temp")
printf '%s\n' "${sum%% *}" > "$manifest"
mv -- "$temp" "$archive"
mv -- "$manifest" "$archive.sha256"
log "OK warehouse backup created (SHA-256 sidecar written)"
printf '%s\n' "$archive"
