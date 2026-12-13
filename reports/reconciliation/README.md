# Reconciliation evidence

The hosted initial backfill took 393.429 seconds and the rerun took 343.543 seconds. Both retained 1,196,128 warehouse facts and 169,082 aggregate cells. The six reruns inserted zero facts. All 12 executions recorded separate audit rows, and both checksums remained identical. [Measured reconciliation report](https://sundaram04.github.io/trippulse-data-engineering/data/evidence/reconciliation.json)

The full CI artifact and published data/evidence/reconciliation.json contain Airflow run IDs for both passes, task counts, audit totals, elapsed times, fact count and analytics checksums.

Each batch checks input = accepted unique + rejected + duplicates. A same-source rerun preserves classifications, records another execution and reports zero inserts. The verifier compares warehouse snapshots and checks all fifteen task states for each real backfill run. The deployed report requires twelve successful executions for six months.
