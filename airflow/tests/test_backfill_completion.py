from datetime import datetime, timezone

from etl.pipeline import STAGES
from scripts import backfill


def test_backfill_waits_for_scheduler_to_finalize_successful_tasks(monkeypatch):
    interval = datetime(2024, 1, 1, tzinfo=timezone.utc)
    completed_run = {
        "run_id": "backfill__2024-02-01T00:00:00+00:00",
        "state": "success",
        "data_interval_start": interval,
        "succeeded_tasks": len(STAGES),
        "failed_tasks": [],
    }
    observations = iter([
        [completed_run | {"completed_at": None}],
        [completed_run | {"completed_at": interval}],
    ])
    sleeps = []
    monkeypatch.setattr(backfill, "airflow", lambda *_: None)
    monkeypatch.setattr(backfill, "metadata_runs", lambda _: next(observations))
    monkeypatch.setattr(backfill.time, "sleep", sleeps.append)

    report = backfill.run_backfill("fixture-initial", ("2024-01",), 12, timeout=30)

    assert sleeps == [backfill.POLL_SECONDS]
    assert report["taskCount"] == len(STAGES)
    assert report["warehouseRunKeys"] == [completed_run["run_id"] + "::fixture-initial"]
