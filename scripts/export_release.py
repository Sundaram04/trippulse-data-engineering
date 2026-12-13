"""Publish aggregate analytics and verified, recorded API responses to a static snapshot."""

import argparse
import hashlib
import json
import os
import shutil
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from urllib.request import Request, urlopen

import psycopg
from psycopg.rows import dict_row

MONTHS = tuple(f"2024-{month:02d}" for month in range(1, 7))
SOURCE_GEOJSON = "https://data.cityofnewyork.us/resource/8meu-9t5y.geojson?$limit=300"
CUBE_SQL = """
SELECT to_char(batch_month, 'YYYY-MM'), pickup_zone_id,
       extract(isodow FROM pickup_at)::integer, pickup_hour, payment_type_id,
       count(*), sum(distance_miles), sum(duration_seconds), sum(fare_amount), sum(total_amount)
FROM warehouse.fact_trips
GROUP BY 1, 2, 3, 4, 5
ORDER BY 1, 2, 3, 4, 5
"""
SQL_EXAMPLES = (
    ("Month-over-month demand", """
WITH monthly AS (
    SELECT batch_month AS month, count(*) AS trips
    FROM warehouse.fact_trips GROUP BY batch_month
), trend AS (
    SELECT month, trips, lag(trips) OVER (ORDER BY month) AS previous_trips
    FROM monthly
)
SELECT month, trips, previous_trips,
       round(100.0 * (trips - previous_trips) / nullif(previous_trips, 0), 2) AS change_pct
FROM trend ORDER BY month
"""),
    ("Peak pickup hours", """
SELECT pickup_hour AS hour, count(*) AS trips,
       dense_rank() OVER (ORDER BY count(*) DESC) AS rank
FROM warehouse.fact_trips
GROUP BY pickup_hour ORDER BY rank, hour LIMIT 8
"""),
    ("Airport pickup routes", """
SELECT src.name AS pickup, dst.name AS dropoff, count(*) AS trips,
       round(avg(fare_amount), 2) AS average_base_fare
FROM warehouse.fact_trips f
JOIN warehouse.dim_taxi_zone src ON src.id = f.pickup_zone_id
JOIN warehouse.dim_taxi_zone dst ON dst.id = f.dropoff_zone_id
WHERE src.id IN (1, 132, 138)
GROUP BY src.name, dst.name
HAVING count(*) >= 10
ORDER BY trips DESC, pickup, dropoff LIMIT 10
"""),
    ("Demand by borough", """
SELECT z.borough, count(*) AS trips
FROM warehouse.fact_trips f
JOIN warehouse.dim_taxi_zone z ON z.id = f.pickup_zone_id
GROUP BY z.borough ORDER BY trips DESC, borough
"""),
)
ENDPOINTS = (
    "/dashboard/summary", "/analytics/hourly-demand", "/analytics/monthly-demand",
    "/analytics/top-zones", "/analytics/peak-hours", "/analytics/fares",
    "/analytics/payment-types", "/analytics/routes", "/analytics/boroughs",
    "/pipeline/batches", "/pipeline/data-quality", "/pipeline/execution-history", "/health",
)


def json_default(value):
    if isinstance(value, Decimal):
        return float(value)
    if hasattr(value, "isoformat"):
        return value.isoformat()
    raise TypeError(f"Unsupported JSON value: {type(value).__name__}")


def write_json(path: Path, data) -> None:
    with path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, default=json_default, separators=(",", ":"), allow_nan=False)
        handle.write("\n")


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def request_json(url: str):
    request = Request(url, headers={"User-Agent": "TripPulse/1.0", "Accept": "application/json"})
    with urlopen(request, timeout=60) as response:
        if response.status != 200:
            raise RuntimeError(f"Expected HTTP 200 from {url}, received {response.status}")
        return json.load(response)


def capture_api(base: str) -> dict:
    base = base.rstrip("/")
    openapi = request_json(base + "/v3/api-docs")
    responses = {
        "/api/v1" + resource: request_json(base + "/api/v1" + resource)
        for resource in ENDPOINTS
    }
    expected = set(responses) | {"/api/v1/trips", "/api/v1/trips/{id}"}
    if not expected.issubset(openapi["paths"]):
        raise ValueError("OpenAPI is missing one or more expected endpoints")
    # Verify row-level routes against live data without exporting the rows.
    page = request_json(base + "/api/v1/trips?page=0&size=1")
    if page["totalElements"] != responses["/api/v1/dashboard/summary"]["tripCount"] or len(page["items"]) != 1:
        raise ValueError("Live trip pagination disagrees with the warehouse summary")
    row = page["items"][0]
    if request_json(f"{base}/api/v1/trips/{row['id']}") != row:
        raise ValueError("Live trip detail disagrees with the list response")
    # Drop host-specific servers from the recorded contract. Local Swagger stays interactive.
    openapi.pop("servers", None)
    return {"openapi": openapi, "responses": responses}


def report_run(row: dict) -> dict:
    return {
        "month": row["batch_month"].strftime("%Y-%m"),
        "runId": row["run_key"],
        "status": row["status"],
        "input": row["input_count"],
        "accepted": row["accepted_count"],
        "duplicates": row["duplicate_count"],
        "rejected": row["rejected_count"],
        "inserted": row["inserted_count"],
        "durationSeconds": row["duration_seconds"],
        "startedAt": row["started_at"],
        "finishedAt": row["finished_at"],
    }


def batch_reports(cursor, reconciliation: dict) -> tuple[list, list, dict]:
    initial_ids = reconciliation["initial"]["warehouseRunKeys"]
    run_keys = initial_ids + reconciliation["rerun"]["warehouseRunKeys"]
    history = [
        report_run(row)
        for row in cursor.execute(
            "SELECT * FROM audit.etl_batch_runs WHERE run_key=ANY(%s) ORDER BY started_at",
            (run_keys,),
        ).fetchall()
    ]
    batches = sorted(
        (row for row in history if row["runId"] in initial_ids), key=lambda row: row["month"]
    )
    reasons = cursor.execute(
        """
        SELECT r.reason, count(*) AS count
        FROM audit.etl_rejected_records r JOIN audit.etl_batch_runs b ON b.id = r.run_id
        WHERE b.run_key = ANY(%s)
        GROUP BY r.reason ORDER BY count DESC, r.reason
        """,
        (initial_ids,),
    ).fetchall()
    metrics = cursor.execute(
        """
        SELECT to_char(b.batch_month, 'YYYY-MM') AS month,
               q.metric_name AS name, q.metric_value AS count
        FROM audit.etl_data_quality_metrics q JOIN audit.etl_batch_runs b ON b.id = q.run_id
        WHERE b.run_key = ANY(%s) ORDER BY 1, 2
        """,
        (initial_ids,),
    ).fetchall()
    if len(history) != 12 or sum(row["count"] for row in reasons) != reconciliation["rejectedCount"]:
        raise ValueError("Rejection details or execution history do not match reconciliation")
    return batches, history, {"rejectionReasons": reasons, "metrics": metrics, "trends": batches}


def native_rerun(reconciliation: dict) -> dict:
    def snapshot(name: str) -> dict:
        raw = reconciliation[name]
        return {
            "factCount": raw["fact_count"],
            "factSha256": raw["fact_sha256"],
            "analyticsSha256": raw["analytics_sha256"],
            "analyticsRows": raw["analytics_rows"],
        }
    return {
        "passed": reconciliation["passed"],
        "runs": reconciliation["runs"],
        "before": snapshot("before"),
        "after": snapshot("after"),
        "initialDurationSeconds": reconciliation["initial"]["durationSeconds"],
        "rerunDurationSeconds": reconciliation["rerun"]["durationSeconds"],
        "insertedOnRerun": sum(row["inserted_count"] for row in reconciliation["rerunAudit"]),
    }


def dashboard_summary(cube: list, zones: list, report: dict, api: dict) -> dict:
    trips = sum(row[5] for row in cube)
    if trips <= 0 or trips != report["acceptedCount"]:
        raise ValueError("Published cube does not match reconciled facts")
    hourly, pickups = defaultdict(int), defaultdict(int)
    for _, zone, _, hour, _, count, *_ in cube:
        hourly[hour] += count
        pickups[zone] += count
    busiest = min(pickups, key=lambda key: (-pickups[key], key))
    peak = min(hourly, key=lambda key: (-hourly[key], key))
    live = api["responses"]["/api/v1/dashboard/summary"]
    expected_fields = {
        "tripCount": trips,
        "inputCount": report["inputCount"],
        "acceptedCount": report["acceptedCount"],
        "rejectedCount": report["rejectedCount"],
        "duplicateCount": report["duplicateCount"],
        "peakHour": peak,
        "busiestPickupZoneId": busiest,
    }
    if any(live[key] != value for key, value in expected_fields.items()):
        raise ValueError("Captured API summary does not match warehouse reconciliation and demand")
    for column, key in [(6, "averageDistanceMiles"), (7, "averageDurationSeconds"), (8, "averageFareAmount")]:
        if abs(float(sum(row[column] for row in cube) / trips) - float(live[key])) > 0.01:
            raise ValueError(f"Captured API metric {key} does not match the weighted aggregate")
    return {
        "input": report["inputCount"],
        "accepted": trips,
        "rejected": report["rejectedCount"],
        "duplicates": report["duplicateCount"],
        "months": len(report["months"]),
        "avgDistance": live["averageDistanceMiles"],
        "avgDurationSeconds": live["averageDurationSeconds"],
        "avgFare": live["averageFareAmount"],
        "peakHour": peak,
        "busiestZone": next(zone["name"] for zone in zones if zone["id"] == busiest),
    }


def normalize_geometry(geo: dict) -> dict:
    features = []
    for feature in geo["features"]:
        props = feature["properties"]
        location_id = int(props["locationid"])
        geometry = feature["geometry"]
        if geometry["type"] not in ("Polygon", "MultiPolygon"):
            raise ValueError(f"Unexpected geometry for zone {location_id}")
        features.append({
            "type": "Feature",
            "properties": {
                "name": str(location_id),
                "LocationID": location_id,
                "zone": props["zone"],
                "borough": props["borough"],
            },
            "geometry": geometry,
        })
    if len(features) < 250:
        raise ValueError("Official zone response is incomplete")
    return {"type": "FeatureCollection", "features": features}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reconciliation", type=Path, required=True)
    parser.add_argument("--testing", type=Path, required=True)
    parser.add_argument("--benchmark", type=Path, required=True)
    parser.add_argument("--geojson-source", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--api", default="http://localhost:8080")
    parser.add_argument("--repository", default="https://github.com/Sundaram04/trippulse-data-engineering")
    parser.add_argument("--workflow-url", default="")
    args = parser.parse_args()
    report = read_json(args.reconciliation)
    if not (report["passed"] and tuple(report["months"]) == MONTHS and
            report["sampleSize"] == 200_000 and report["inputCount"] == 1_200_000):
        raise ValueError("Static release requires the verified official six-month run")
    api = capture_api(args.api)
    with psycopg.connect(os.environ["TRIPPULSE_DSN"], row_factory=dict_row) as connection:
        connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        zones = connection.execute(
            "SELECT id, name, borough FROM warehouse.dim_taxi_zone ORDER BY id"
        ).fetchall()
        payments = connection.execute("SELECT id, name FROM warehouse.dim_payment_type ORDER BY id").fetchall()
        with connection.cursor(row_factory=psycopg.rows.tuple_row) as cube_cursor:
            cube = cube_cursor.execute(CUBE_SQL).fetchall()
        batches, history, quality = batch_reports(connection, report)
        sql = [
            {"title": title, "query": sql.strip(), "rows": connection.execute(sql).fetchall()}
            for title, sql in SQL_EXAMPLES
        ]
    summary = dashboard_summary(cube, zones, report, api)
    args.output.mkdir(parents=True, exist_ok=True)
    evidence = args.output / "evidence"
    evidence.mkdir(exist_ok=True)
    root = Path(os.environ["TRIPPULSE_WORK_DIR"])
    manifests = []
    for row in report["initialAudit"]:
        month = row["batch_month"][:7]
        run_directory = hashlib.sha256(row["run_key"].encode()).hexdigest()[:20]
        manifest = read_json(root / "runs" / month / run_directory / "manifest.json")
        manifests.append(manifest)
    write_json(evidence / "manifests.json", manifests)
    shutil.copyfile(args.reconciliation, evidence / "reconciliation.json")
    shutil.copyfile(args.benchmark, evidence / "performance.json")
    if args.geojson_source:
        geo = read_json(args.geojson_source)
    else:
        geo = request_json(SOURCE_GEOJSON)
    write_json(args.output / "taxi-zones.geojson", normalize_geometry(geo))
    write_json(args.output / "dashboard.json", {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "repository": args.repository,
        "workflowUrl": args.workflow_url,
        "summary": summary,
        "zones": zones,
        "payments": payments,
        "cube": cube,
        "batches": batches,
        "quality": quality,
        "executionHistory": history,
        "rerun": native_rerun(report),
        "api": api,
        "sql": sql,
        "testing": read_json(args.testing),
    })


if __name__ == "__main__":
    main()
