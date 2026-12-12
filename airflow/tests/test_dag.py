from pathlib import Path

from airflow.models.dagbag import DagBag

from etl.pipeline import STAGES


def test_dag_import_schedule_task_order_and_retry_policy():
    dag_dir = Path(__file__).resolve().parents[1] / "dags"
    bag = DagBag(dag_folder=str(dag_dir), include_examples=False)
    assert bag.import_errors == {}
    dag = bag.get_dag("nyc_taxi_monthly_etl")
    assert len(dag.tasks) == 15
    assert dag.catchup is False
    assert dag.max_active_runs == 1
    for index, name in enumerate(STAGES):
        task = dag.get_task(name)
        assert task.upstream_task_ids == ({STAGES[index - 1]} if index else set())
        assert task.retries == 2
        assert task.retry_exponential_backoff is True
        assert task.on_failure_callback is not None
