from datetime import datetime, timezone

import pytest

from orchestration.batch_config import audit_run_key, batch_month, sample_size


INTERVAL = datetime(2024, 3, 1, tzinfo=timezone.utc)


def test_backfill_uses_historical_interval():
    assert batch_month("backfill", INTERVAL, {}) == "2024-03"


def test_scheduled_run_allows_two_months_for_publication():
    assert batch_month("scheduled", INTERVAL, {}) == "2024-01"


def test_manual_execution_requires_explicit_month():
    assert batch_month("manual", None, {"month": "2024-06"}) == "2024-06"
    with pytest.raises(ValueError, match="month"):
        batch_month("manual", None, {})


@pytest.mark.parametrize("month", ["2024-13", "24-06", "2024-6", "../month"])
def test_rejects_invalid_month(month):
    with pytest.raises(ValueError, match="month"):
        batch_month("manual", None, {"month": month})


def test_default_and_fixture_sample_size():
    assert sample_size({}) == 200_000
    assert sample_size({"sample_size": 12}) == 12
    for invalid in (True, "12", 0, 200_001):
        with pytest.raises(ValueError, match="sample_size"):
            sample_size({"sample_size": invalid})


def test_backfill_passes_use_distinct_audit_keys_for_reused_airflow_run_id():
    run_id = "backfill__2024-02-01T00:00:00+00:00"
    assert audit_run_key(run_id, {"verification_group": "test-initial"}) == run_id + "::test-initial"
    assert audit_run_key(run_id, {"verification_group": "test-rerun"}) == run_id + "::test-rerun"
    assert audit_run_key("manual-execution", {}) == "manual-execution"
    with pytest.raises(ValueError, match="verification_group"):
        audit_run_key(run_id, {"verification_group": "../unsafe"})
