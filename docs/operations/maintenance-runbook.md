# Maintenance runbook

**Daily.** Check alerts and the latest health report, inspect storage and memory headroom, and verify expected Airflow successes. Follow up on failed attempts and stale backups.

**Weekly.** Verify an archive in a disposable restore environment. Check log rotation, Docker disk use and image pins. Confirm that logs and backups remain private.

**Before a change.** Record service health and validate a backup. Review image and dependency changes, including database major versions. Rehearse the change on an isolated project and agree a rollback procedure.

**After a change.** Verify API readiness, a warehouse query, Airflow DAG status, scrape and alert evaluation, and Grafana query access. If checks fail, use the [incident response runbook](incident-response.md).
