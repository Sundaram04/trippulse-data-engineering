# Synthetic fixtures

Run `python -m etl fixtures --output data/fixtures/generated` to build six small TLC-shaped Parquet files and a zone CSV. Each file has twelve synthetic input rows. The cases cover valid trips, a matched refund, a missing optional passenger count, a known unknown zone, a repeated record and seven mutually exclusive rejection reasons. The release workflows use the original TLC data for public analytics.
