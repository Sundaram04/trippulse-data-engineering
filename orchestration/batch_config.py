import re
from datetime import date, datetime
from typing import Any


def batch_month(run_type: str, interval: datetime | None, config: dict[str, Any]) -> str:
    if "month" in config:
        month = config["month"]
        if not isinstance(month, str) or not re.fullmatch(r"\d{4}-\d{2}", month):
            raise ValueError("month must use YYYY-MM")
        try:
            date.fromisoformat(month + "-01")
        except ValueError as exc:
            raise ValueError("month must identify a calendar month") from exc
        if run_type != "manual":
            raise ValueError("month overrides are only available for manual runs")
        return month
    if run_type == "manual" or interval is None:
        raise ValueError("A manual run requires an explicit month")
    month_index = interval.year * 12 + interval.month - 1
    if run_type == "scheduled":
        month_index -= 2
    year, zero_based_month = divmod(month_index, 12)
    return f"{year:04d}-{zero_based_month + 1:02d}"


def sample_size(config: dict[str, Any]) -> int:
    size = config.get("sample_size", 200_000)
    if type(size) is not int or not 1 <= size <= 200_000:
        raise ValueError("sample_size must be an integer from 1 to 200000")
    return size


def audit_run_key(run_id: str, config: dict[str, Any]) -> str:
    group = config.get("verification_group")
    if group is None:
        return run_id
    if not isinstance(group, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", group):
        raise ValueError("verification_group must use 1–64 letters, digits, underscores or hyphens")
    return f"{run_id}::{group}"
