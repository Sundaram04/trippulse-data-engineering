FROM eclipse-temurin:17.0.21.1_2-jre-noble@sha256:115348f555cbf3025f5e4815e942538d642038a74976b6236cd6130f3b039004 AS spark-java
FROM apache/airflow:3.4.1-python3.12@sha256:b988b8debfe3aa993395fb5d276547e50c0e4dd38f53ecac457cb38586b8e3e7

USER root
COPY --from=spark-java /opt/java/openjdk /opt/java/openjdk
RUN apt-get update \
    && apt-get install -y --no-install-recommends postgresql-client \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /opt/trippulse/work /opt/airflow/private \
    && chown -R airflow:0 /opt/trippulse /opt/airflow/private \
    && chmod 0770 /opt/airflow/private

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
COPY --chown=airflow:0 monitoring/airflow_exporter.py monitoring/airflow_exporter.py

ENV JAVA_HOME=/opt/java/openjdk \
    PATH=/opt/java/openjdk/bin:$PATH \
    PYTHONPATH=/opt/trippulse \
    PYSPARK_PYTHON=python \
    PYSPARK_DRIVER_PYTHON=python \
    SPARK_LOCAL_IP=127.0.0.1

RUN java -version \
    && python -m etl fixtures --output data/fixtures
