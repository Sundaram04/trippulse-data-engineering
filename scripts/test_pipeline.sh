#!/usr/bin/env bash
set -euo pipefail

test_database="trippulse_test_$$"
createdb --maintenance-db="$TRIPPULSE_DSN" "$test_database"
trap 'dropdb --maintenance-db="$TRIPPULSE_DSN" --if-exists "$test_database"' EXIT
PGPASSWORD="$(python -c 'from os import environ; from urllib.parse import urlsplit; print(urlsplit(environ["TRIPPULSE_DSN"]).password)')"
export PGPASSWORD
export TRIPPULSE_TEST_DSN="postgresql://trippulse@postgres:5432/$test_database"
export COVERAGE_FILE="$TRIPPULSE_WORK_DIR/.coverage"
python -m pip install --disable-pip-version-check -r etl/requirements-test.lock
python -m pytest etl/tests airflow/tests -o "cache_dir=$TRIPPULSE_WORK_DIR/.pytest_cache" \
  --cov=etl --cov-config=etl/.coveragerc --cov-report=term-missing \
  --cov-report="json:$TRIPPULSE_WORK_DIR/coverage-python.json" \
  --junitxml="$TRIPPULSE_WORK_DIR/junit-python.xml"
