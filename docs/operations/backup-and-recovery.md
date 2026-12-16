# PostgreSQL backup and recovery

```bash
bash scripts/operations/backup_postgres.sh backups
bash scripts/operations/verify_backup.sh backups/trippulse-TIMESTAMP-SUFFIX.dump
```

The archive is a compressed custom-format PostgreSQL 17 warehouse dump. Keep it with its SHA-256 sidecar. Verification checks the digest and table of contents, restores into PostgreSQL 17 in a disposable container with no networking or TripPulse mounts, then checks fact and audit queries. Allow storage for the archive and its expanded database.

The archive covers the warehouse database. PostgreSQL cluster roles, Airflow metadata, .env and monitoring volumes have separate recovery needs. For an actual recovery, initialize a separate compatible target with the repository’s roles, rehearse the restore, then validate ownership, reader grants, reconciliation and API readiness before requesting cutover. Keep the original warehouse intact during drills.

A local retention starting point is seven daily and four weekly copies. Review retention against size and recovery needs. Keep a protected second copy, and periodically restore an archive. A SHA-256 sidecar proves integrity relative to the saved digest.
