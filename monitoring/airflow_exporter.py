"""Export low-cardinality snapshots of the TripPulse DAG from Airflow 3.4."""

import argparse
import json
import logging
import os
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.error import URLError
from urllib.request import urlopen

import psycopg2

DAG_ID = "nyc_taxi_monthly_etl"
HEALTH_URL = os.getenv("AIRFLOW_HEALTH_URL", "http://127.0.0.1:8080/api/v2/monitor/health")
COMPONENTS = ("metadatabase", "scheduler", "dag_processor")
RUN_STATES = ("queued", "running", "failed", "success")
TASK_STATES = ("success", "failed", "running", "up_for_retry")
LOG = logging.getLogger(__name__)


def component_health():
    """Distinguish transport availability from Airflow component health."""
    try:
        with urlopen(HEALTH_URL, timeout=2) as response:
            payload = json.load(response)
        return {"api_server": 1, **{
            name: int((payload.get(name) or {}).get("status") == "healthy")
            for name in COMPONENTS
        }}
    except (OSError, URLError, ValueError, AttributeError):
        return dict.fromkeys(("api_server", *COMPONENTS), 0)


def pipeline_metrics():
    """Read a consistent snapshot with no mutations or credentials in the output."""
    with closing(psycopg2.connect(
        host="postgres", dbname="airflow", user="airflow",
        password=os.environ["AIRFLOW_METADATA_PASSWORD"],
        connect_timeout=2, options="-c statement_timeout=1500",
    )) as connection:
        connection.set_session(readonly=True, isolation_level="REPEATABLE READ")
        with connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT run_id, state, EXTRACT(EPOCH FROM (end_date - start_date))
                FROM dag_run WHERE dag_id = %s ORDER BY id DESC LIMIT 1
                """, (DAG_ID,),
            )
            latest = cursor.fetchone()
            cursor.execute(
                """
                SELECT EXTRACT(EPOCH FROM max(end_date))
                FROM dag_run WHERE dag_id = %s AND state = 'success'
                """, (DAG_ID,),
            )
            last_success, = cursor.fetchone()
            counts = {}
            retries = 0
            if latest:
                cursor.execute(
                    """
                    SELECT state, count(*), sum(GREATEST(coalesce(try_number, 1) - 1, 0))
                    FROM task_instance
                    WHERE dag_id = %s AND run_id = %s AND archived_reason IS NULL
                    GROUP BY state
                    """, (DAG_ID, latest[0]),
                )
                for state, count, retry_count in cursor.fetchall():
                    counts[state] = count
                    retries += retry_count
            return latest, last_success, counts, retries


def render_metrics(health, snapshot):
    def gauge(name, description, values):
        yield f"# HELP {name} {description}"
        yield f"# TYPE {name} gauge"
        for labels, value in values:
            yield f"{name}{labels} {value}"

    yield from gauge("trippulse_airflow_component_healthy", "Airflow component health (1=healthy).",
                     ((f'{{component="{name}"}}', value) for name, value in health.items()))
    yield from gauge("trippulse_airflow_metadata_up", "Metadata snapshot query success.",
                     [("", int(snapshot is not None))])
    if snapshot is None:
        return
    latest, success, counts, retries = snapshot
    dag = f'dag="{DAG_ID}"'
    if latest:
        _, state, duration = latest
        yield from gauge("trippulse_airflow_dag_state", "Most recently created DAG run state (one-hot).",
                         ((f'{{{dag},state="{value}"}}', int(state == value)) for value in RUN_STATES))
        yield from gauge("trippulse_airflow_tasks", "Current task states in the most recently created DAG run.",
                         ((f'{{{dag},state="{value}"}}', counts.get(value, 0)) for value in TASK_STATES))
        yield from gauge("trippulse_airflow_task_retries", "Attempts beyond the first on retained task instances.",
                         [(f"{{{dag}}}", retries)])
        if duration is not None:
            yield from gauge("trippulse_airflow_run_duration_seconds", "Most recent DAG run elapsed time.",
                             [(f"{{{dag}}}", float(duration))])
    if success is not None:
        yield from gauge("trippulse_airflow_last_success_timestamp_seconds", "Most recent successful run end time.",
                         [(f"{{{dag}}}", float(success))])


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/metrics":
            self.send_error(404)
            return
        health = component_health()
        snapshot = None
        try:
            snapshot = pipeline_metrics()
        except psycopg2.Error as error:
            # libpq messages can include connection metadata.
            LOG.warning("Airflow metadata query failed type=%s", type(error).__name__)
        payload = ("\n".join(render_metrics(health, snapshot)) + "\n").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_request(self, code="-", size="-"):
        if code != 200:
            LOG.warning("Exporter HTTP request failed status=%s", code)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-health", action="store_true")
    args = parser.parse_args()
    if args.check_health:
        health = component_health()
        unhealthy = [component for component, status in health.items() if not status]
        if unhealthy:
            parser.exit(1, "Unhealthy Airflow components: " + ", ".join(unhealthy) + "\n")
        return
    if not os.getenv("AIRFLOW_METADATA_PASSWORD"):
        parser.exit(2, "Missing Airflow metadata password.\n")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    with HTTPServer(("0.0.0.0", 9118), Handler) as server:
        LOG.info("Serving TripPulse Airflow metrics")
        server.serve_forever()


if __name__ == "__main__":
    main()
