import logging
import os
from datetime import datetime, timedelta, timezone

from airflow.sdk import DAG, get_current_context, task
from airflow.timetables.interval import CronDataIntervalTimetable

from etl.pipeline import STAGES, execute_stage, record_failure
from orchestration.batch_config import audit_run_key, batch_month, sample_size


LOGGER = logging.getLogger(__name__)
UTC = timezone.utc


def parameters(context):
    run = context["dag_run"]
    config = dict(run.conf or {})
    return (
        batch_month(run.run_type, context.get("data_interval_start"), config),
        audit_run_key(run.run_id, config),
        sample_size(config),
    )


def report_failure(context):
    task_id = context["task_instance"].task_id
    error_type = type(context.get("exception")).__name__
    LOGGER.error("event=task_failed task_id=%s exception_type=%s", task_id, error_type)
    try:
        month, run_key, _ = parameters(context)
        detail = f"{task_id} failed ({error_type})"
        record_failure(month, run_key, detail)
    except Exception as error:
        LOGGER.error("event=task_failure_audit_failed task_id=%s exception_type=%s",
                     task_id, type(error).__name__)


def report_retry(context):
    instance = context["task_instance"]
    LOGGER.warning("event=task_retry task_id=%s try_number=%s exception_type=%s",
                   instance.task_id, instance.try_number, type(context.get("exception")).__name__)


def create_stage(stage):
    @task(task_id=stage, do_xcom_push=False, execution_timeout=timedelta(minutes=20))
    def run():
        month, run_key, size = parameters(get_current_context())
        LOGGER.info("stage=%s month=%s run_id=%s sample_size=%d", stage, month, run_key, size)
        execute_stage(stage, month, run_key, sample_size=size)

    return run()


with DAG(
    dag_id="nyc_taxi_monthly_etl",
    description="Ingest and reconcile monthly NYC TLC Yellow Taxi trips",
    start_date=datetime(2024, 1, 1, tzinfo=UTC),
    end_date=(
        datetime(2024, 7, 1, tzinfo=UTC)
        if os.getenv("TRIPPULSE_HISTORICAL_ONLY") == "1"
        else None
    ),
    schedule=CronDataIntervalTimetable("0 0 1 * *", timezone="UTC"),
    catchup=False,
    max_active_runs=1,
    default_args={
        "retries": 2,
        "retry_delay": timedelta(seconds=20),
        "retry_exponential_backoff": True,
        "max_retry_delay": timedelta(minutes=3),
        "on_failure_callback": report_failure,
        "on_retry_callback": report_retry,
    },
    tags=["trippulse", "nyc-tlc", "warehouse"],
) as nyc_taxi_monthly_etl:
    previous = None
    for stage_id in STAGES:
        current = create_stage(stage_id)
        if previous is not None:
            previous >> current
        previous = current
