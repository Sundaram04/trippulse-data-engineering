# Reconciliation evidence

The full CI artifact and published data/evidence/reconciliation.json contain Airflow run IDs for both passes, task counts, audit totals, elapsed times, fact count and analytics checksums.

Each batch checks input = accepted unique + rejected + duplicates. A same-source rerun preserves classifications, records another execution and reports zero inserts. The verifier compares warehouse snapshots and checks all fifteen task states for each real backfill run. The deployed report requires twelve successful executions for six months.
