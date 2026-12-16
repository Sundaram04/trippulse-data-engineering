# Platform architecture

```mermaid
flowchart LR
  TLC[NYC TLC Parquet] --> AF[Airflow / PyArrow / Spark]
  AF --> PG[(PostgreSQL warehouse and Airflow metadata)]
  PG --> API[Spring Boot API]
  PG --> S[Validated release snapshot]
  API --> S --> WEB[React / Nginx and GitHub Pages]
  PG --> PE[PostgreSQL exporter]
  AF --> AE[Airflow exporter]
  PG --> AE
  Linux[Docker engine Linux host] --> NE[Node Exporter]
  API --> BB[Blackbox Exporter]
  WEB --> BB
  G[Grafana] --> BB
  P[Prometheus] -. scrapes .-> API
  P -. scrapes .-> PE
  P -. scrapes .-> AE
  P -. scrapes .-> NE
  P -. scrapes .-> BB
  G -->|queries| P
  P -->|alerts| AM[Local Alertmanager]
```

Compose DNS resolves service names on the bridge. The API serves requests on port 8080 and exposes Actuator on unpublished port 8081. PostgreSQL uses port 5432 for the warehouse and separate Airflow metadata database. Grafana queries Prometheus server-side. The Blackbox Exporter probes from inside the bridge. The PostgreSQL exporter uses the warehouse reader. Airflow monitoring checks component health and queries metadata in a bounded read-only transaction using the Airflow login.

Host ports bind to loopback. Docker Desktop Node Exporter metrics describe its Linux engine VM. Linux shell scripts describe the Linux environment where they run. The Pages site continues to serve its validated snapshot without a connection to running services.
