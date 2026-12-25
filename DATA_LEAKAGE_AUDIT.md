# Leakage audit • 22 December 2026

> Phase 8.1 update — The Phase 7 status below is historical. [Experimental authorization](TRAINING_ELIGIBILITY.md) now covers six strict M15 tasks. [Prospective collection](FORWARD_TESTING.md) is active for features only. Deployment remains blocked.

**Result — passed for the specified offline development build. Training remains blocked.**

- Dataset D7.2, features X7.1, labels Y7.2, eligibility Q7.1. Strict cutoff 2026-12-22 16:16 UTC.
- Run 89aa5b2be149dd818d87e5b7236bb287f53fa3e1e0b8f996e01ccdfe5dcb7476.
- Transformation source digest 4669cd2f810a5e51541ca2f867b333503b24d7b8f231b99e7e0ca81106d42626.

|Control|Evidence and result|
|---|---|
|Source boundary|The PostgreSQL transaction was read-only. Query scope excludes synthetic and protected overlaps. A second guard checks venue, XAUUSD, closed status, source and protected clocks. Only prior aggregate acquisition counts were read from the reconciliation report.|
|Availability|Checked 6,711,936 populated feature values over 36,796 rows. Source closes, event clocks, mode, registry keys, numeric bounds and finite values passed. Each observed value shares the row availability clock, with supporting source clocks retained separately.|
|Pivots and patterns|Reject premature anchors. Consume lifecycle events only at their recorded close. A zone observer takes immutable values after each transition. Mutation tests change later highs, ticks and spread and compare the earlier prefix.|
|Timeframe isolation|Backward search, frame expiry, same M1 continuity run, membership checks and delayed H1 fixture. A supporting value with a future clock is rejected.|
|Label boundary|673,419 label rows passed timestamp, segment-end, mode, uniqueness, configuration and quality checks. The Parquet input file has 240 predictors and 15 lineage fields. Target, outcome, future horizon, entry, ambiguity and continuous outcome columns are absent.|
|Gap and order|Stop at the first interruption. Short H4 durations must exactly match the configured broker grid. OHLC ties remain ambiguous without reconstructing lower bars. Fixtures exercise stop-first, target-first, double touches, missing sub-bars and censoring.|
|Split integrity|Every illustrative fold retained only outcomes strictly before its embargo boundary. Tests also reject mixed identities, unordered rows and protected horizons.|
|Partition isolation|Separate mode directory, mode in config hash and per-row checks. Synthetic fixtures run outside the publication path. Browser tests verified the isolated empty state.|
|Incremental equivalence|Moving cutoff from 16:16 to 16:17 added one M1 candle. Compared every earlier feature record for exact equality, including event and source clocks. All 36,796 matched. Restoring the original cutoff reused every vector. Labels may legitimately mature as later outcomes arrive.|

The first provisional build exposed an incorrect ordering of signed high and low in the barrier function and an incorrect denominator for aggregate missingness. Hand-calculated tests detected both. The corrected publication supersedes trial outputs. Only the audited pointer is authoritative.

This audit covers reconstructed market-time causality, stored inputs, deterministic fixtures and one observed append. It cannot prove historical ingestion latency, freedom from all upstream data revisions, independent event labels or future performance. No protected outcomes or prospective samples were evaluated.

**Viva — Can a lifecycle's final score be an earlier feature?** No. Use the score attached to the last event already observed at prediction time.
