# Monthly ETL

Run from the project root with Python 3.12, Java 17, the pinned `etl/requirements.lock` dependencies and a PostgreSQL warehouse DSN in `TRIPPULSE_DSN`. Docker Compose supplies the supported service environment. The CLI shares its fifteen stage functions with `nyc_taxi_monthly_etl`.

```sh
python -m etl migrate
python -m etl run --month 2024-01 --run-key january-initial
python -m etl snapshot --output .runtime/january-initial.json
python -m etl run --month 2024-01 --run-key january-repeat
python -m etl snapshot --output .runtime/january-repeat.json
```

Use an isolated database with the `--fixture-dir` option. Generate the test inputs with `python -m etl fixtures --output data/fixtures/generated` and run with `--sample-size 12`. To run database tests, set `TRIPPULSE_TEST_DSN` to an empty disposable database and use `python -m pytest etl/tests`.

## Sampling and identity

The six historical input files and zone lookup are checked against the versioned official-source manifest. PyArrow reads original metadata and projects pickup timestamps for stratification. Pandas identifies the NYC pickup day for the batch month. Rows with an invalid or out-of-month pickup date have a separate stratum and are eligible for sampling. The sampler allocates the requested total proportionally using largest remainders and draws without replacement with NumPy PCG64 and seed `202401`. It streams the selected rows in original order using PyArrow. The package lock and input hashes identify the environment and source data used to reproduce the draw.

Each run has a `manifest.json` under `<TRIPPULSE_WORK_DIR>/runs/<YYYY-MM>/<run-key-hash>/`. It records the input source URL and file, original and sampled row counts, date processed, source and zone lookup SHA-256, sample position SHA-256, physical schema and the batch’s stable dataset fingerprint. The SHA-256 of little-endian 64-bit original row positions identifies the exact draw without storing row-level data in the manifest. A new unique run key records a new execution. A task retry uses the same key and run directory.

## Row ledger

Spark uses the first matching rejection condition as the primary reason. This keeps rejection totals exclusive. Accepted candidates and duplicate ranks are tracked separately.

1. Required values are pickup and drop-off times, zone IDs, distance, payment and vendor codes, base fare, and total amount. Passenger count is optional. Its recorded values must be whole numbers from zero to nine.
2. Pickup must be in the batch’s NYC wall-clock month. Drop-off must follow pickup by at least one second and at most 24 hours. Trips can end in the next month. The source has no UTC offset, so the reported elapsed duration is the difference in local civil timestamps, which can diverge from elapsed time near a daylight-saving transition.
3. Distances are finite and between zero and 500 miles. Base fare and total amounts are finite and between −10,000 and 10,000 USD. Both bounds flag exceptional records for review. Each pair must have consistent signs when both values are nonzero. Signed refunds and fare adjustments remain in the sample, including compatible zero amounts. Fare and total are stored separately and the fare aggregate is a signed sum of recorded base fare.
4. Zone identifiers must exist in the lookup. TLC codes `264` and `265` represent known unknown and outside-NYC zones and remain in the warehouse. Missing or unrecognized IDs are rejected. Payment and vendor IDs must match their reference code sets.
5. The trip fingerprint is SHA-256 of an ordered JSON struct of the ten required TLC fields and nine supplementary fields available during the study, with an explicit null representation. Column names, field order and timestamp representation stay stable. The public records do not provide a reliable trip identifier. Two real trips with identical supplied fields can collapse to one, and a revised duplicate with any distinct field can survive as a different record.

The staging COPY loads classified candidates, rejects and duplicate ranks. The fact transaction binds the immutable source, inserts eligible facts once, preserves rejected records and quality measures, verifies the fact count and commits one reconciled audit row. Accepted records from an earlier execution of the same month count as accepted again. PostgreSQL uniqueness ensures they insert zero new rows. The audit and verified execution report expose this distinction.

The audit’s success status indicates the warehouse commit. Airflow also records the status of the subsequent analytical refresh and export tasks. A failure after commit can be retried at the failed task using the same run key. The execution report records completion of all fifteen stages.

## Outputs

- `execution-report.json` records status, row counts, source/sample identity, transaction duration and stage timings.
- `quality.json` contains candidate, rejection and within-batch duplicate measurements.
- `dashboard-data.json` contains one monthly aggregate cube at month, pickup zone, ISO weekday, pickup hour and payment type grain.
- `python -m etl snapshot` hashes ordered warehouse facts, including API surrogate IDs, cube values and materialized demand to compare executions against the same warehouse. The aggregate release script captures the validated dashboard and Java responses.
