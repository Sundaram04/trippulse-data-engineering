# TripPulse interview preparation

## Business and data

1. **What operational question does TripPulse answer?** It shows when and where Yellow Taxi pickups concentrate, with analyses by pickup zone, borough, hour and weekday. The same snapshot shows how much source data was accepted.
2. **Why use 200,000 rows per month?** A fixed monthly budget makes the six-month build feasible on standard runners and gives each month comparable sample size.
3. **What does a change in monthly sampled trip count mean?** Each month starts at the same sample size. Differences in accepted counts reflect quality and eligibility as well as sampled demand, so those counts cannot estimate month-over-month NYC volume.
4. **Why is the official source checksum important?** The checksum fingerprints the source bytes used by a measured run. It detects a replaced or incomplete file and can reproduce the exact input version later.
5. **How did you ensure coverage across the month?** The deterministic sampler spreads rows across days and uses the configured seed to select physical row positions reproducibly. The manifest describes the actual allocation algorithm and its limitations.
6. **What limits the raw data?** TLC receives records from technology providers. The sample includes only Yellow Taxi trips in the six chosen source months.
7. **Why keep fallible source timestamps in local time?** Pickup-hour charts answer local staffing and travel questions. TLC publishes NYC wall time, so the implementation preserves that clock and documents daylight-saving ambiguity.
8. **Why separate base fare from total amount?** The total can include tips, taxes and surcharges. Separate fields let a reader interpret the base fare and the net total correctly.
9. **How do you handle refunds?** The validator retains bounded, sign-compatible negative values and records refund candidates. Net sums include accepted refunds.
10. **How do you handle unknown zones?** Official unknown/outside IDs remain labeled. Values missing from the reference lookup are rejected.

## Pipeline and data quality

11. **What does PyArrow do?** It inspects physical Parquet types and metadata, reads batches and writes portable intermediate data with a stable schema.
12. **What does PySpark do?** It normalizes the trip fields, checks durations and range rules, computes fingerprints, and writes the transformed rows. The warehouse receives the resulting classified candidates.
13. **What does Pandas do?** It parses the much smaller Taxi Zone Lookup reference data and preserves the codes and labels needed for the dimension.
14. **Why validate physical types first?** If a required timestamp or amount changes type, implicit coercion can silently change comparison meaning. The input contract checks required columns and compatible types before sampling.
15. **Is missing passenger count fatal?** No. It remains null and is counted separately. Supplied values are validated against the supported integer range.
16. **What is the reconciliation identity?** Input equals accepted unique plus rejected plus duplicate. These outcomes are mutually exclusive.
17. **How do you avoid double-counting a corrupt duplicate?** Rejection takes precedence. The pipeline only ranks and deduplicates valid candidates.
18. **What data does a reject record keep?** The run ID, source row offset, primary reason and original structured payload. It is stored in a private audit table.
19. **What does a trip fingerprint represent?** It represents a canonical source tuple. Equivalent tuples produce the same SHA-256 hash, which allows the warehouse to prevent repeated inserts.
20. **What are the limitations of fingerprint deduplication?** Trips with identical reported fields can be legitimate separate trips. Partial changes to the same trip can produce distinct fingerprints. TLC lacks a trusted trip ID in these files.
21. **What makes the load idempotent?** Stable sample identities, a per-month input signature and globally unique fingerprints let the same source be reconciled without new facts.
22. **Is accepted count the same as inserted count?** The accepted count classifies input. Inserted counts newly written facts during that execution. A rerun can accept the same rows and insert zero.
23. **How is a partial load handled?** The loader stages per execution, then writes facts and audit counts within a transaction. Retried staging can safely replace that run's intermediate data.
24. **What makes a source revision different from a retry?** A revision changes the recorded source signature, so the loader detects the change instead of quietly mixing two versions of a month.
25. **How are failures monitored?** Airflow records states and retry history. The warehouse stores per-run outcomes and timings, and the dashboard surfaces reconciliation and execution history.

## Warehouse and SQL

26. **Why use a star schema?** Shared dimensions define consistent dates, times, zones and codes. A trip fact keeps measures and foreign keys at one predictable grain.
27. **Why reference taxi zones twice?** Pickup and drop-off are separate roles of a single conformed zone dimension.
28. **Why use a unique constraint even after deduplication?** The database covers concurrent or repeated load attempts. An application-only check can race.
29. **Why load through PostgreSQL COPY?** COPY streams many prevalidated rows through one bulk operation. It reduces per-row statement overhead and preserves staging transaction boundaries.
30. **Why keep the fact table unpartitioned for this release?** The six-month sample fits a single indexed fact table. Partitioning by month complicates a global fingerprint uniqueness guarantee.
31. **Where do the window functions help?** Ranks identify busiest hours or zones, LAG computes previous-month metrics, and LEAD supports forward comparison.
32. **What distinguishes RANK, DENSE_RANK and ROW_NUMBER?** RANK leaves gaps after ties, DENSE_RANK does not, and ROW_NUMBER gives each ordered row a distinct position.
33. **Why use a materialized view?** Hourly zone combinations repeat across reports. The stored aggregate provides reusable computations with a known refresh boundary.
34. **How did you benchmark the index?** Compare repeated EXPLAIN ANALYZE plans with and without the index under the same parameters and current database. Verify equivalent outputs and inspect buffers as well as timings.
35. **How did you verify repeatability?** Compare before and after fact count, sorted fact fingerprint hash and aggregate hash. Confirm matching source/sample evidence and twelve distinct successful audit executions.

## Services and release

36. **Why expose both metrics and trips through an API?** Aggregate endpoints serve reporting. The paginated trip endpoint supports local investigation of source-level contributions.
37. **How do you constrain API access?** The database login has SELECT grants limited to required relations, and the service uses read-only transaction boundaries. Input validation and allowlisted sorting protect the query contract.
38. **Why paginate with stable ordering?** For equal sort values a unique tie-breaker makes page boundaries predictable for an unchanged dataset.
39. **What is Swagger used for?** It exposes the live request and response contracts, query arguments, error responses and interactive calls against the local API.
40. **How do you compare the API and warehouse?** Capture aggregate API responses into the snapshot only after the counts, dominant demand values and weighted measures agree with independent warehouse calculations.
41. **How can GitHub Pages filter demand without a backend?** The browser groups previously validated aggregate cells by the selected dimensions. Weighted metrics sum additive measures before dividing by summed trips.
42. **What do browser tests prove?** Fixture tests cover navigation, filters and layout. The release test also renders the real snapshot on desktop and mobile before public deployment.
43. **Why separate fixture CI and the full run?** Fixtures make PR feedback quicker and target exceptional cases. The full workflow proves data volume, orchestration, bulk load and release checks with official files.
44. **How can you reuse a validated export?** The deployment workflow accepts the successful full-run ID, checks provenance, downloads the artifact, reruns release validation and packages the current frontend with it.
45. **What would you improve at higher scale?** Use full-source or weighted metrics for volume estimates, expand operational alerts, calibrate data-quality thresholds and revisit partitioning and refresh models.
