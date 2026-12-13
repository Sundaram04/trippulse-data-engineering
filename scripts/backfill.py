"""Execute two sequential Airflow backfills and verify warehouse idempotency."""

import argparse
import json
import subprocess
import sys
import time
import uuid
from datetime import date
from pathlib import Path

import psycopg
from airflow import settings
from sqlalchemy import text

from etl.pipeline import STAGES
from orchestration.batch_config import audit_run_key

DAG_ID = "nyc_taxi_monthly_etl"
MONTHS = tuple(f"2024-{month:02d}" for month in range(1, 7))
POLL_SECONDS = 5


def airflow(*args: str) -> None:
    subprocess.run(["airflow", *args], check=True)


def snapshot() -> dict:
    result = subprocess.run(
        [sys.executable, "-m", "etl", "snapshot"],
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def metadata_runs(group: str) -> list[dict]:
    with settings.Session() as session:
        rows = session.execute(
            text("""
                SELECT dr.run_id, dr.state, dr.data_interval_start, b.completed_at,
                       (SELECT count(*) FROM task_instance ti
                        WHERE ti.dag_id=dr.dag_id AND ti.run_id=dr.run_id
                          AND ti.working_set IS TRUE AND ti.state='success') AS succeeded_tasks,
                       ARRAY(SELECT ti.task_id FROM task_instance ti
                             WHERE ti.dag_id=dr.dag_id AND ti.run_id=dr.run_id
                               AND ti.working_set IS TRUE AND ti.state='failed'
                             ORDER BY ti.task_id) AS failed_tasks
                FROM dag_run dr JOIN backfill b ON b.id=dr.backfill_id
                WHERE dr.dag_id=:dag AND dr.run_type='backfill'
                  AND dr.conf ->> 'verification_group'=:run_group
                ORDER BY dr.data_interval_start
            """),
            {"dag": DAG_ID, "run_group": group},
        ).mappings().all()
        return [dict(row) for row in rows]


def run_backfill(group: str, months: tuple[str, ...], size: int, timeout: int) -> dict:
    start = time.monotonic()
    airflow(
        "backfill", "create", "--dag-id", DAG_ID,
        "--from-date", months[0] + "-01T00:00:00Z",
        "--to-date", months[-1] + "-01T00:00:00Z",
        "--reprocess-behavior", "completed", "--max-active-runs", "1",
        "--dag-run-conf", json.dumps({"verification_group": group, "sample_size": size}),
    )
    last_states = None
    while time.monotonic() - start < timeout:
        runs = metadata_runs(group)
        states = tuple(
            (row["state"], row["succeeded_tasks"], row["completed_at"] is not None)
            for row in runs
        )
        if states != last_states:
            print(f"{group}: {states}", flush=True)
            last_states = states
        failed = [(row["run_id"], row["failed_tasks"]) for row in runs if row["state"] == "failed"]
        if failed:
            raise RuntimeError(f"Airflow backfill failed: {failed}")
        if len(runs) == len(months) and all(
            row["state"] == "success" and row["completed_at"] is not None for row in runs
        ):
            actual = tuple(row["data_interval_start"].strftime("%Y-%m") for row in runs)
            if actual != months or any(row["succeeded_tasks"] != len(STAGES) for row in runs):
                raise RuntimeError(f"Backfill completed with unexpected intervals or tasks: {runs}")
            return {
                "runIds": [row["run_id"] for row in runs],
                "warehouseRunKeys": [
                    audit_run_key(row["run_id"], {"verification_group": group}) for row in runs
                ],
                "durationSeconds": round(time.monotonic() - start, 3),
                "taskCount": sum(row["succeeded_tasks"] for row in runs),
            }
        time.sleep(POLL_SECONDS)
    raise TimeoutError(f"{group} did not finish within {timeout} seconds.")


def audit_runs(dsn: str, keys: list[str]) -> list[dict]:
    with psycopg.connect(dsn, row_factory=psycopg.rows.dict_row) as connection:
        return connection.execute(
            """
            SELECT run_key, batch_month, status, input_count, accepted_count,
                   rejected_count, duplicate_count, inserted_count, source_sha256,
                   sample_sha256, dataset_fingerprint, duration_seconds
            FROM audit.etl_batch_runs WHERE run_key=ANY(%s) ORDER BY batch_month
            """,
            (keys,),
        ).fetchall()


def verify(first: list[dict], rerun: list[dict], before: dict, after: dict,
           size: int, months: tuple[str, ...]) -> None:
    if before != after:
        raise ValueError(f"Warehouse changed during rerun: {before} -> {after}")
    if len(first) != len(months) or len(rerun) != len(months):
        raise ValueError("Audit history is missing one or more Airflow runs")
    for month, initial, repeat in zip(months, first, rerun, strict=True):
        for row in (initial, repeat):
            if row["batch_month"] != date.fromisoformat(month + "-01") or row["status"] != "SUCCEEDED":
                raise ValueError(f"Unexpected audit status or month: {row['run_key']}")
            if row["input_count"] != size or sum(
                row[field] for field in ("accepted_count", "rejected_count", "duplicate_count")
            ) != size:
                raise ValueError(f"Batch does not reconcile: {row['run_key']}")
            if any(not row[column] or len(row[column]) != 64
                   for column in ("source_sha256", "sample_sha256", "dataset_fingerprint")):
                raise ValueError(f"Missing source, sample, or dataset checksum: {row['run_key']}")
        comparable = set(initial) - {"run_key", "inserted_count", "duration_seconds"}
        if (repeat["run_key"] == initial["run_key"] or repeat["inserted_count"] != 0
                or any(initial[key] != repeat[key] for key in comparable)):
            raise ValueError(f"Rerun differs from initial audit for {month}")
    if before["fact_count"] != sum(row["accepted_count"] for row in first):
        raise ValueError("Warehouse fact count does not match the six-month scope")


def main() -> None:
    import os

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample-size", type=int, default=200_000)
    parser.add_argument("--single-month", choices=MONTHS)
    parser.add_argument("--timeout", type=int, default=4200, help="Seconds per backfill")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    months = (args.single_month,) if args.single_month else MONTHS
    group = uuid.uuid4().hex[:12]
    start = time.monotonic()
    initial = run_backfill(f"{group}-initial", months, args.sample_size, args.timeout)
    before = snapshot()
    repeat = run_backfill(f"{group}-rerun", months, args.sample_size, args.timeout)
    after = snapshot()
    dsn = os.environ["TRIPPULSE_DSN"]
    first_audit = audit_runs(dsn, initial["warehouseRunKeys"])
    repeat_audit = audit_runs(dsn, repeat["warehouseRunKeys"])
    verify(first_audit, repeat_audit, before, after, args.sample_size, months)
    report = {
        "passed": True,
        "months": months,
        "sampleSize": args.sample_size,
        "factCount": before["fact_count"],
        "inputCount": sum(row["input_count"] for row in first_audit),
        "acceptedCount": sum(row["accepted_count"] for row in first_audit),
        "rejectedCount": sum(row["rejected_count"] for row in first_audit),
        "duplicateCount": sum(row["duplicate_count"] for row in first_audit),
        "initial": initial,
        "rerun": repeat,
        "runs": len(first_audit) + len(repeat_audit),
        "before": before,
        "after": after,
        "initialAudit": first_audit,
        "rerunAudit": repeat_audit,
        "durationSeconds": round(time.monotonic() - start, 3),
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, default=str, indent=2) + "\n", encoding="utf-8")
    print(f"Verified {len(months)} backfilled months and {len(months)} reruns.")


if __name__ == "__main__":
    main()
