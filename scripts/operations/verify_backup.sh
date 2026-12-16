#!/usr/bin/env bash
source "${BASH_SOURCE[0]%/*}/common.sh"
(( $# == 1 )) && [[ $1 != -* ]] || usage_error "Usage: $0 BACKUP.dump"
archive=$1
need sha256sum
open_log scripts backups
if [[ ! -s $archive || ! -s $archive.sha256 ]]; then
    log 'INVALID backup and SHA-256 sidecar are required'
    exit 64
fi
actual=$(sha256sum < "$archive")
read -r expected < "$archive.sha256"
if [[ ${actual%% *} != "$expected" ]]; then
    log 'CRITICAL backup SHA-256 mismatch'
    exit 2
fi
docker_ready
# Resolve the pinned image from the repository, independently of a running database.
need python3
image=$(compose config --format json | python3 -c 'import json,sys; print(json.load(sys.stdin)["services"]["postgres"]["image"])')
# No network and no TripPulse mounts. The image owns a disposable anonymous PGDATA volume.
if ! docker run --rm -i --network none --user postgres --entrypoint bash "$image" -euc '
    scratch=$PGDATA/verification
    mkdir "$scratch"
    cat > "$scratch/archive.dump"
    pg_restore --list "$scratch/archive.dump" >/dev/null
    initdb -D "$scratch/data" --auth-local=trust --auth-host=reject >/dev/null
    pg_ctl -D "$scratch/data" -o "-c listen_addresses= -c unix_socket_directories=/tmp" -w start >/dev/null
    trap "pg_ctl -D \"$scratch/data\" -m fast -w stop >/dev/null" EXIT
    createdb -h /tmp restore_verification
    pg_restore -h /tmp --dbname=restore_verification --exit-on-error --no-owner --no-privileges "$scratch/archive.dump"
    psql -X -h /tmp -d restore_verification -v ON_ERROR_STOP=1 -tAc "
        SELECT count(*) AS restored_facts FROM warehouse.fact_trips;
        SELECT count(*) AS restored_batches FROM audit.etl_batch_runs;"
' < "$archive"; then
    log 'CRITICAL isolated restore verification failed'
    exit 2
fi
log 'OK isolated restore and warehouse read checks succeeded'
