# Test evidence

The official-data release passed all 24 Python and Airflow tests, 26 Java tests and five Playwright browser tests. Coverage measured 89.43% for ETL application lines and 96.72% for Java application lines. The separate frontend unit suite passed six tests. [Full-run evidence](https://github.com/Sundaram04/trippulse-data-engineering/actions/runs/49080345736/artifacts/16662293523) · [Continuous Integration](https://github.com/Sundaram04/trippulse-data-engineering/actions/runs/49080343658)

The full workflow publishes Pytest JUnit and coverage JSON, Java Surefire/Failsafe JUnit and JaCoCo reports, and Playwright output. The dashboard records executed test counts and Python and Java coverage from those reports. Fixture CI and the full official-data run have separate evidence. The application code coverage objective is 80% for Python and Java.

- Python tests exercise extraction, schema validation, typed normalization, rejection, fingerprinting, staged transactions and repeat loads.
- Airflow tests exercise DAG import, dependencies, run parameters and retries. Fixture CI runs one historical month and its rerun through Airflow.
- Java tests exercise validation, controller responses, service behavior and warehouse integration with PostgreSQL.
- Frontend tests exercise filter aggregation and browser rendering on desktop and mobile.

[Workflow executions](https://github.com/Sundaram04/trippulse-data-engineering/actions) · [Full workflow results](https://github.com/Sundaram04/trippulse-data-engineering/actions/workflows/full-etl.yml)
