#!/usr/bin/env bash
set -euo pipefail

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  --set=airflow_password="$TRIPPULSE_AIRFLOW_DB_PASSWORD" \
  --set=reader_password="$TRIPPULSE_READER_PASSWORD" <<'SQL'
CREATE ROLE airflow LOGIN PASSWORD :'airflow_password';
CREATE DATABASE airflow OWNER airflow;
REVOKE CONNECT ON DATABASE airflow FROM PUBLIC;
CREATE ROLE trippulse_reader LOGIN PASSWORD :'reader_password';
GRANT CONNECT ON DATABASE trippulse TO trippulse_reader;
SQL
