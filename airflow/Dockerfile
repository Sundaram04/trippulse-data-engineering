FROM apache/airflow:3.4.1-python3.12

USER root
RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-17-jre-headless postgresql-client \
    && rm -rf /var/lib/apt/lists/*
RUN mkdir -p /opt/trippulse/work && chown -R airflow:0 /opt/trippulse

USER airflow
WORKDIR /opt/trippulse
COPY --chown=airflow:0 etl/requirements.lock /tmp/trippulse-requirements.lock
RUN pip install --no-cache-dir -r /tmp/trippulse-requirements.lock \
    && pip check
COPY --chown=airflow:0 etl etl
COPY --chown=airflow:0 airflow airflow
COPY --chown=airflow:0 orchestration orchestration
COPY --chown=airflow:0 database database
COPY --chown=airflow:0 data data
COPY --chown=airflow:0 scripts scripts

ENV PYTHONPATH=/opt/trippulse \
    PYSPARK_PYTHON=python \
    PYSPARK_DRIVER_PYTHON=python \
    SPARK_LOCAL_IP=127.0.0.1

RUN python -m etl fixtures --output data/fixtures
