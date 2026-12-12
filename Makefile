.PHONY: init start backfill verify-fixtures stop

init:
	python scripts/init_env.py --historical-only

start:
	docker compose up -d --wait postgres airflow backend frontend

backfill:
	docker compose exec -T airflow python scripts/backfill.py --output /opt/trippulse/work/reconciliation.json

verify-fixtures:
	docker compose exec -T airflow bash scripts/test_pipeline.sh

stop:
	docker compose down
