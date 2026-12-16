from pathlib import Path
from runpy import run_path
from types import SimpleNamespace

from airflow.sdk.api.datamodels._generated import DagRunType

from etl.pipeline import STAGES


DAG_PATH = Path(__file__).resolve().parents[1] / "dags" / "nyc_taxi_monthly_etl.py"


def test_dag_import_schedule_task_order_and_retry_policy():
    dag = run_path(str(DAG_PATH))["nyc_taxi_monthly_etl"]
    assert dag.dag_id == "nyc_taxi_monthly_etl"
    assert len(dag.tasks) == 15
    assert dag.catchup is False
    assert dag.max_active_runs == 1
    for index, name in enumerate(STAGES):
        task = dag.get_task(name)
        assert task.upstream_task_ids == ({STAGES[index - 1]} if index else set())
        assert task.retries == 2
        assert task.retry_exponential_backoff is True
        assert task.on_failure_callback is not None


def test_failure_callback_records_stage_and_run_without_exception_secrets(monkeypatch):
    callback = run_path(str(DAG_PATH))["report_failure"]
    failures = []
    monkeypatch.setitem(callback.__globals__, "record_failure", lambda *args: failures.append(args))
    callback({
        "dag_run": SimpleNamespace(run_type="manual", conf={"month": "2024-01"}, run_id="manual-test"),
        "task_instance": SimpleNamespace(task_id="validate_schema"),
        "exception": ValueError("private failure details"),
    })
    assert failures == [("2024-01", "manual-test", "validate_schema failed (ValueError)")]


def test_manual_run_preserves_sdk_run_type_when_parsing_task_parameters():
    parameters = run_path(str(DAG_PATH))["parameters"]
    run = SimpleNamespace(run_type=DagRunType.MANUAL, run_id="manual__fixture",
                          conf={"month": "2024-01", "sample_size": 12})

    assert parameters({"dag_run": run}) == ("2024-01", "manual__fixture", 12)
