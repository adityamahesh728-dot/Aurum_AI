# Phase 9 validation · 23 December 2026

## Strict historical observations

Run `.venv/bin/python -m scripts.validate9` against the configured archive. This development example evaluates 91 consecutive M5 closes from 22 December 2026 10:50 through 18:20 UTC inclusive. Each scan evaluates 15 definitions in two directions. Timings include local historical reads and Python computation. Median 539 ms, nearest-rank p95 853 ms, maximum 1.764 s. This is a single serial sample with prefix reuse.

| Status | Directional observations |
|---|---:|
| Conditions satisfied |11|
| Incompatible market |1,126|
| Data quality blocked |780|
| Monitoring |689|
| Awaiting confirmation |73|
| Developing |51|

There were 2,719 non-passing observations. Of the 11 matches, chronological advancement produced 10 first confirmations across four rejections, three block retracements, one double, one retest and one range breakout. A repeated block close retained its earlier confirmation. This count depends on the episode definition. It supplies no evidence of profitability. No strategy parameters were selected from this replay.

At 12:40 UTC a bearish double top scored 75 with reference 3582.95 and no visible structural target. At 16:30 a bearish breakout and retest scored 45. At 16:35 a bullish block retracement scored 60. See STRATEGY_SCENARIOS.md for arithmetic. No market event was inferred from synthetic tests. Session definitions remain gated pending reviewed dates. Short strict histories, particularly higher frames, can yield no eligible setup.

## Regime stability

Run `sh scripts/run83.sh -m scripts.stability9` on the same first 18 strict M15 development sequences as the frozen descriptive study. No outcomes or protected records enter the comparison. Original coverage was 219/1,573 and R84.1 coverage was 1,104/1,573. Only adjacent classified pairs within a sequence count.

| Pair population | Pairs | Original switches | Experimental R84.1 switches |
|---|---:|---:|---:|
| Shared |157|9 (5.73%)|13 (8.28%)|
| Original alone |30|2|—|
| R84.1 alone |833|—|189|
| Neither |535|—|—|

Original overall 11/187 (5.88%) and R84.1 overall 202/990 (20.40%) compare different populations. R84.1 requires less initialization, so it also measures shorter segments. Of its switches, 136 involved range versus directional labels. Its immediate range/ATR and signed alignment thresholds permit frequent transitions. The matched gap is smaller but persists. This decomposition cannot establish causality or predictive value. Neither classifier changed.

## Reproduction

- `sh scripts/run83.sh -m pytest -q` passed 425 tests including 53 new cases. A Starlette TestClient deprecation warning remains. Synthetic tests cover signed gates, missing features, price and detector fixtures for every rule, stale data, lifecycle, DST, immutable storage, replay mutations and isolation.
- `.venv/bin/python -m scripts.test_ledger84` passed in a rolled-back PostgreSQL transaction. The frozen protocol digest remained cce9a31e4363199ecd2581da49f6973c5071c8677a5e0105395eda4c72d76c48.
- In frontend, npm run build passed and npm test passed all 14 previous browser tests. node check-lab.mjs passed. node check-strategies.mjs checks local archive rendering, 30 hypotheses, filters, next close, viewport overflow and browser errors at widths 1440 and 390. Create data/reports/phase9 before capturing screenshots. AURUM_URL overrides the default local UI for this check.
- The historical study measures observation frequency only. No simulation, protected validation, training or prospective outcome tuning. No verified session examples in this sample. The full research archive was not benchmarked.

**Viva — Why count observations separately from confirmations?** One setup may persist across multiple closes. Counting every matching close as a new independent opportunity can exaggerate evidence.
