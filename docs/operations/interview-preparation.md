# Platform engineering interview preparation

1. **What does TripPulse do, and what did the operations work add?** It processes and publishes NYC taxi demand samples. The local Compose profile provides live readiness, resource and pipeline metrics, local alerting, repeatable checks and recovery exercises.
2. **Why can an API scrape succeed during an outage?** Actuator can serve process metrics on 8081 while warehouse-backed readiness on 8080 returns 503. Check both signals before diagnosing the cause.
3. **What does CPU utilization mean in TripPulse?** Bash measures changes in Linux /proc/stat across one second. Prometheus takes the non-idle fraction of a five-minute per-CPU rate and averages across logical CPUs.
4. **Why use MemAvailable?** Linux can reclaim some cached memory under pressure. Used percent is derived from what remains available for new allocations.
5. **How does load average differ from CPU percentage?** Load counts runnable and uninterruptible tasks over time. Resource contention can raise load even if CPU has idle time. Compare with core count and I/O.
6. **Where do you look first for a disk alert?** Find the filesystem with df. Attribute usage with du and Docker disk statistics. The lab uses an 8 MiB tmpfs for safe shell-path verification.
7. **How are bash exit codes useful?** Exit 0 means success, 1 warning, 2 critical, 3 unknown, and 64 invalid inputs. Cron and a combined report can act on that distinction.
8. **How do you prevent cron surprises?** Set an explicit PATH, use absolute paths and run under the Docker-enabled user. Use flock to avoid overlapping recurring checks. Verify from the cron environment.
9. **How do you keep credentials out of logs?** Consume generated .env through Compose, log generic errors, and use in-container environment variables for PostgreSQL tools. Never capture full rendered Compose configuration in incident evidence.
10. **How do you keep host logs bounded?** Use logrotate to rotate individual append logs with restricted permissions. Docker has its own rotating stdout driver and Airflow task logs are persisted separately.
11. **What is the difference between a counter and a gauge?** A counter accumulates until reset. Request rates use rate or increase to account for resets. A gauge can move either way, like RAM usage or retained task counts.
12. **Why build latency from histogram buckets?** Prometheus can aggregate cumulative request buckets and calculate p95. The result is estimated from bucket boundaries and needs enough traffic to be actionable.
13. **How are labels chosen?** Spring uses route templates and bounded protocol labels. The Airflow exporter emits one DAG and fixed states without a label per run or task attempt.
14. **What does Grafana provisioning buy?** The repository specifies dashboards and the stable datasource UID. A fresh environment loads consistent queries without importing JSON by hand.
15. **Why do some dashboard panels initially have no data?** The latest-run series appears after a DAG exists. Last success appears after completion. Workload request rates need samples from real API requests.
16. **How do you distinguish alert transitions?** A true expression becomes pending for the configured hold, then firing. Alertmanager groups and displays alerts. Recovery clears the expression and resolves the alert.
17. **Why gate 5xx and latency alerts on traffic?** On a quiet API, a single request creates noisy statistics. The rules require a minimum count and a sustained breach.
18. **What happens when Prometheus itself stops?** Its local engine stops evaluating rules. Independent bash probes and service health can detect that. An external watchdog would cover outages outside this laptop stack.
19. **Why use internal service DNS?** Inside a container, localhost is its own network namespace. Compose resolves names like backend and postgres to the correct containers on the private bridge.
20. **What separates readiness and liveness?** Readiness answers whether the service can do its job now. A running process or open port only shows some liveness. Compose’s restart policy responds to process exits.
21. **How does Airflow report scheduler failure?** Read the component’s JSON health field. The API can return a successful HTTP response while the scheduler heartbeat is stale.
22. **How does an Airflow schema upgrade affect metrics?** The exporter queries the version-specific Airflow 3.4 metadata schema with short timeouts in a read-only transaction. An upgrade needs a fixture run and schema/query checks.
23. **How did you fail an Airflow task safely?** The lab hides one bundled fixture in an isolated container. Restore that fixture, clear the one affected run’s stage and verify the same run completes.
24. **How do you verify a Docker restart?** Send TERM internally to the disposable frontend and compare engine RestartCount on the same container. Verify the HTTP endpoint and healthy status afterward.
25. **What does a Grafana restart panel count?** It counts start timestamp changes observed in scrapes. Docker inspect reports restarts for the current container and recreation resets that counter.
26. **How does TripPulse confirm a backup is usable?** It generates a custom-format dump and SHA-256 sidecar, then performs a restore in a network-isolated PostgreSQL container and reads fact and audit counts.
27. **Why is a dump not everything needed for disaster recovery?** It contains the warehouse database and schema. Roles, credentials, Airflow metadata, monitoring state and runtime data need their own plans.
28. **How do you diagnose a PostgreSQL outage?** Compare exporter reachability, pg_up, database container health and API readiness. Confirm the database recovers before restarting dependent processes.
29. **What Windows vs. Linux gap remains?** Docker Desktop’s Node Exporter instruments the Linux engine. Windows services, NTFS and host event logs need diagnostics at the Windows layer.
30. **What would you show PhonePe in a short demo?** Start the fixture stack, explain a live probe and actual DAG signal, trigger an isolated outage, inspect the alert and logs, restore service, then verify the warehouse. Relate follow-on patch rehearsal and DNS triage to the role.
