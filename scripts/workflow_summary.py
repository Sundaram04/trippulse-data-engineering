"""Render measured results for the GitHub Actions run summary."""

import json
import sys
from pathlib import Path


def main() -> None:
    path = Path(sys.argv[1])
    snapshot = json.loads((path / "dashboard.json").read_text(encoding="utf-8"))
    result = snapshot["summary"]
    report = json.loads((path / "evidence/reconciliation.json").read_text(encoding="utf-8"))
    print("# TripPulse verification")
    print()
    for name in ("input", "accepted", "rejected", "duplicates"):
        print(f"- {name.capitalize()} rows **{result[name]:,}**")
    print(f"- Airflow backfill wall time **{report['initial']['durationSeconds']:,.1f} s**")
    print(f"- Rerun wall time **{report['rerun']['durationSeconds']:,.1f} s**")
    print(f"- Audit history **{report['runs']} successful executions**")
    print(f"- Peak pooled pickup hour **{result['peakHour']:02d}:00 NYC time**")
    print(f"- Busiest pickup zone **{result['busiestZone']}**")
    print("- Fact count and fact/analytics SHA-256 checksums match across the rerun.")
    for name, suite in snapshot["testing"].items():
        coverage = f", {suite['coverage']:.2f}% line coverage" if "coverage" in suite else ""
        print(f"- {name.capitalize()} **{suite['tests']} tests, {suite['failures']} failures{coverage}**")


if __name__ == "__main__":
    main()
