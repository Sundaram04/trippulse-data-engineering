"""Gate deployment on authentic six-month, reconciled and tested aggregate output."""

import argparse
import json
from pathlib import Path


def validate(root: Path) -> None:
    snapshot = json.loads((root / "dashboard.json").read_text(encoding="utf-8"))
    reconciliation = json.loads((root / "evidence/reconciliation.json").read_text(encoding="utf-8"))
    manifests = json.loads((root / "evidence/manifests.json").read_text(encoding="utf-8"))
    performance = json.loads((root / "evidence/performance.json").read_text(encoding="utf-8"))
    geometry = json.loads((root / "taxi-zones.geojson").read_text(encoding="utf-8"))
    for layout in ('desktop', 'mobile'):
        screenshot = root / 'evidence' / f'dashboard-{layout}.png'
        if not screenshot.read_bytes().startswith(bytes.fromhex('89504e470d0a1a0a')):
            raise ValueError(f'Invalid {layout} dashboard screenshot')
    summary = snapshot["summary"]
    expected_months = {f"2024-{month:02d}" for month in range(1, 7)}
    if (summary["input"] != 1_200_000 or summary["months"] != 6
            or summary["input"] != summary["accepted"] + summary["rejected"] + summary["duplicates"]
            or {batch["month"] for batch in snapshot["batches"]} != expected_months
            or any(batch["input"] != 200_000 or batch["status"] != "SUCCEEDED"
                   for batch in snapshot["batches"])
            or len(manifests) != 6):
        raise ValueError("Missing or inconsistent six-month evidence")
    if (not reconciliation["passed"] or reconciliation["before"] != reconciliation["after"]
            or reconciliation["runs"] != 12 or reconciliation["factCount"] != summary["accepted"]
            or any(run["inserted_count"] for run in reconciliation["rerunAudit"])
            or len(snapshot["executionHistory"]) != 12):
        raise ValueError("Idempotency or execution history verification is incomplete")
    if (sum(row[5] for row in snapshot["cube"]) != summary["accepted"]
            or len(geometry["features"]) < 250
            or not performance["equivalent_results"]):
        raise ValueError("Incomplete aggregate, zone geometry, or performance verification")
    if any(snapshot["testing"][suite]["tests"] <= snapshot["testing"][suite]["skipped"]
           or snapshot["testing"][suite]["failures"] != 0
           for suite in ("python", "java", "frontend")):
        raise ValueError("The release does not contain successful test reports")
    for path in ("/api/v1/trips", "/api/v1/trips/{id}"):
        if path not in snapshot["api"]["openapi"]["paths"] or path in snapshot["api"]["responses"]:
            raise ValueError("Trip endpoints must have schemas and no public row-level captures")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    validate(args.directory)
    print(f"Validated the aggregate release at {args.directory}")


if __name__ == "__main__":
    main()
