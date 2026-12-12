#!/usr/bin/env bash
set -euo pipefail

psql "$TRIPPULSE_DSN" -v ON_ERROR_STOP=1 -c 'CREATE DATABASE trippulse_test'
export TRIPPULSE_TEST_DSN="${TRIPPULSE_DSN%/trippulse}/trippulse_test"
python -m pip install --disable-pip-version-check -r etl/requirements-test.lock
python -m pytest etl/tests airflow/tests \
  --cov=etl --cov-config=etl/.coveragerc --cov-report=term-missing --cov-report="json:$TRIPPULSE_WORK_DIR/coverage-python.json" \
  --junitxml="$TRIPPULSE_WORK_DIR/junit-python.xml"
