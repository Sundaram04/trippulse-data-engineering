#!/usr/bin/env bash
set -euo pipefail

python -m etl migrate
psql "$TRIPPULSE_DSN" -v ON_ERROR_STOP=1 <<'SQL'
GRANT USAGE ON SCHEMA warehouse, analytics, audit TO trippulse_reader;
GRANT SELECT ON ALL TABLES IN SCHEMA warehouse, analytics TO trippulse_reader;
GRANT SELECT ON audit.etl_batch_runs, audit.etl_data_quality_metrics TO trippulse_reader;
ALTER ROLE trippulse_reader SET default_transaction_read_only = on;
SQL
