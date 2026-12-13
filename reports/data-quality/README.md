# Data quality evidence

The six-month release reconciled 1,200,000 sampled inputs into 1,196,128 accepted trips, 3,872 rejects and zero duplicates. The 3,872 rejects comprise 3,512 invalid monetary values, 316 nonpositive durations, 28 invalid distances, nine pickups outside their source month and seven durations outside the allowed range. The warehouse accepted 99.68% of sampled rows. [Verified release](https://github.com/Sundaram04/trippulse-data-engineering/actions/runs/49080345736)

The dashboard and full GitHub Actions artifact contain measured acceptance counts, rejection codes, missing optional passenger and unknown-zone candidates, duplicate counts and monthly trends. Each row has one final outcome. Within valid candidates, fingerprint equality determines duplication. Rejection codes represent the first applicable primary rule.

TLC taxi zones 264 and 265 are official unknown/outside categories. TripPulse retains them as labeled categories. IDs absent from the lookup are rejected. A missing passenger count remains null. Supplied counts must be integers from 0 through 9.

Negative values may represent refunds. Within configured bounds, records with sign-compatible fare and total are retained, flagged in data-quality metrics and included in net recorded sums. Opposite-sign pairs and out-of-bounds values are rejected. Zero fares and distances may be valid. Completeness flags and reconciliation outcomes answer different questions.
