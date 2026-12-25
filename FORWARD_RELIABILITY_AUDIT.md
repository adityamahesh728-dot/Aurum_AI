# Timestamp reconciliation · S8.4.1

Run `.venv/bin/python -m scripts.reconcile14` locally. The [118-row private ledger](data/reports/phase14/ledger-118-1798112771.csv) includes UTC reference, deadline, exact export when available, stored ingestion, arrival, availability, panel recording, reason, feature flag, cause, sleep interval, regime, bar range and result state. Epoch times are seconds. Filter n=50 through 106 inclusive. No probabilities or outcome labels are exported. The earlier 107-row preliminary capture conservatively missed sleep because Wake Requests were incorrectly treated as actual wakes. The corrected parser requires a recorded wake and has a regression fixture. Retain both artifacts.

|Reference ranks|Origins|Issued|LATE|MISSED|CLOCK|Issued / origins|
|---|---:|---:|---:|---:|---:|---:|
|1–49|49|27|20|2|0|55.10%|
|50–106|57|15|28|12|2|26.32%|
|1–106|106|42|48|14|2|39.62%|
|1–118 at audit extraction|118|54|48|14|2|45.76%|

Each denominator counts unique ordered panel references. Each issued reference generates six correlated forecasts. This reconstruction assumes no subsequent insertion of earlier references between historical reports. The two original totals reproduce exactly. Rejections are terminal. At Phase 13, 38 resolved + 3 pending + 1 missing = 42. At extraction, 41 of those 42 resolved and one remained missing. Across 118, 49 resolved + 4 pending + 1 missing = 54. Missing outcome is distinct from a missed issuance.

## Causes and eligibility

Among the additional 57, 16 had true collector eligibility, 37 false and four had no row. Across 106 the counts were 43, 58 and five. The collector flag can reflect lateness. Full eligibility requires schema, clock, freshness, completeness, feed and integrity checks at issuance. 15 of 57 passed all gates. A counterfactual total eligible absent outages is unknowable. Using only feature-positive rows would systematically omit failures.

For 36 unissued origins the recorded macOS sleep interval covered the full 120-second window. This is strong interruption evidence even though upstream export timing is often absent. For 37 LATE/MISSED cases ingestion was already late, including those 36. Rank 89 had late ingestion without full-window sleep evidence. Ranks 56 and 88 failed CLOCK with feature availability after the panel's recording clock. Rank 81 and 91 show delayed collector arrival after timely ingestion. Rank 85 had features available at about +80 seconds but a late panel record at about +1,615 seconds. The three root causes remain unknown. No proof isolates DB contention, feature compute, estimator runtime, maintenance or worker failure there. A blank exact export timestamp cannot prove export failure.

## Selection bias

Within these 57, issued / total by six-hour UTC block was 3/24, 8/12, 4/5 and 0/16 respectively. By observed regime it was 11/34 uncertain, 2/3 high-volatility expansion, 2/2 range-bound, 0/1 upward trend and 0/17 unknown. For M15 high-low range at least five price units it was 9/35 versus 6/22 below five. This descriptive cutoff was used only to summarize availability. Neither regime counts nor these adjacent timestamps support causal inference. Missingness is concentrated by time and missing context, so the issued sample cannot represent all sessions.

Keep plugged-in sessions awake with explicit owner control and measure latency across natural sleep/wake cycles. Never backdate forecasts, extend deadlines or drop failures. The scheduled reviewer alone determines the authorized ordered review set.

An independent cross-check counted observer polls in each inclusive two-minute window. The 36 sleep assignments plus both CLOCK rejections had zero polls and complete sleep coverage (38/42 unissued in total). Keep CLOCK as the primary protocol reason. Each of the four other failures had exactly one poll, at +13.9, +77.5, +118.0 and +4.6 seconds for ranks 81, 85, 89 and 91 respectively. The 15 successes had 306 polls in total, range 2–24 per window. The observer is a separate process. Its silence cannot independently prove issuer downtime. Rerunning the reconciliation now includes observer_polls, with incomplete observation windows left blank.

At 12:00 UTC the ongoing services reached 119 origins, 55 issued, 50 resolved, four pending and one missing. The existing reviewer wrote the [first authorized aggregate review](ML_VALIDATION_AUDIT.md). No individual predictions are published.
