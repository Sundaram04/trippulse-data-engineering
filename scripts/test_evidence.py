"""Summarize coverage and test counts directly from test runner reports."""

import argparse
import json
from pathlib import Path
from xml.etree import ElementTree


def junit(paths: list[Path]) -> dict:
    results = {"tests": 0, "failures": 0, "skipped": 0}
    if not paths:
        raise ValueError("No JUnit result files found")
    for path in paths:
        root = ElementTree.parse(path).getroot()
        suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
        for suite in suites:
            for key in results:
                results[key] += int(suite.get(key, "0"))
            results["failures"] += int(suite.get("errors", "0"))
    return results


def required_success(result: dict) -> dict:
    if result["tests"] <= result["skipped"] or result["failures"]:
        raise ValueError(f"Test evidence does not show successful test execution: {result}")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", type=Path, default=Path(".runtime"))
    parser.add_argument("--java", type=Path, default=Path("backend/target"))
    parser.add_argument("--playwright", type=Path)
    parser.add_argument("--dashboard", type=Path)
    args = parser.parse_args()
    if args.playwright:
        stats = json.loads(args.playwright.read_text(encoding="utf-8"))["stats"]
        result = required_success({
            "tests": stats["expected"] + stats["unexpected"] + stats["flaky"] + stats["skipped"],
            "failures": stats["unexpected"] + stats["flaky"],
            "skipped": stats["skipped"],
        })
        if args.dashboard is None:
            parser.error("--dashboard is required with --playwright")
        dashboard = json.loads(args.dashboard.read_text(encoding="utf-8"))
        dashboard["testing"]["frontend"] = result
        args.dashboard.write_text(json.dumps(dashboard, separators=(",", ":")) + "\n", encoding="utf-8")
        return
    python_evidence = required_success(junit([args.runtime / "junit-python.xml"]))
    coverage = json.loads((args.runtime / "coverage-python.json").read_text(encoding="utf-8"))
    python_evidence["coverage"] = round(coverage["totals"]["percent_covered"], 2)
    java_evidence = required_success(junit(sorted(args.java.glob("*-reports/TEST-*.xml"))))
    root = ElementTree.parse(args.java / "site" / "jacoco" / "jacoco.xml").getroot()
    line = root.find("./counter[@type='LINE']")
    if line is None:
        raise ValueError("No Java line coverage counter")
    covered = int(line.get("covered", "0"))
    missed = int(line.get("missed", "0"))
    java_evidence["coverage"] = round(100 * covered / (covered + missed), 2)
    (args.runtime / "testing.json").write_text(
        json.dumps({"python": python_evidence, "java": java_evidence}, indent=2) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
