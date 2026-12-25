# Phase 6 validation record

Local canonical XAUUSD, cutoff 22 December 2026 10:50 UTC (1797936600). Default parameters, protected holdout excluded. This is a bounded implementation check without independent expert labels.

## Phase 5 review

Run `.venv/bin/python -m scripts.pattern_review` with the configured local database. All 43 detector definitions retain their thresholds and [prior fixture review](PATTERN_VALIDATION.md).

|Mode and frame|Family|Candidates|Distinct detection times|Confirmed|Against bias|Later failed|Later expired|
|---|---|---:|---:|---:|---:|---:|---:|
|Strict M1|Candlestick|252|186|251|38|82|67|
|Strict M1|Reversal|3|3|2|1|1|0|
|Strict M1|Continuation|2|2|2|1|1|0|
|Strict M15|Candlestick|14|12|14|2|6|0|
|Strict M15|Reversal and continuation individually|0|0|0|0|0|0|
|Research M15|Candlestick|141|102|139|13|42|26|
|Research M15|Reversal|1|1|0|0|0|0|0|
|Research M15|Continuation|2|2|2|1|1|1|

Totals reproduce 255/257, 14/14 and 141/144. Narrow candle bounds allow either direction to confirm over 15 eligible closes with a 0.15 ATR buffer and point floor. Classic reversals are directional. 102 strict M1 candle confirmations occurred within one nominal interval and 231 within five. The first crossing survives a later failure. Separate counts now distinguish bias disagreement, pre-break expiry, retest expiry and failure. One M1 candle still awaited confirmation. One reversal in each of strict M1 and research M15 invalidated before confirmation. Two research candles expired before confirmation. No duplicate IDs or evidence of dropped failures in these segments. Overlapping labels, short selected windows, continuity resets and censoring limit generalization. Confirmation says nothing about profitability.

Additional strict M1 discovery at 18:00 UTC each December 1–21, deduplicated by ID, found ten previously unseen types. Double Top 40, Rectangle Consolidation 11, Ascending Triangle 6, Rising Wedge 5, Symmetrical Triangle 4, Inverse Head and Shoulders 3, Triple Bottom 3, Three white soldiers 2, Rounding Bottom and Top one each. Both flags and both pennants still lack examples under the eight-bar 3 ATR impulse, retracement and contact constraints. Head and Shoulders and Triple Top also lack examples under their pivot geometry and symmetry rules. Synthetic coverage cannot establish empirical accuracy.

## Phase 6 observations

|Strict frame|Eligible bars|All transition records|Warm local request ms|
|---|---:|---:|---:|
|M1|298|825|86|
|M5|142|360|55|
|M15|47|83|57|
|H1|11|0|52|
|H4|2|0|44|

Counts include lifecycle updates, wicks and simultaneous labels. H1 and H4 were insufficient. M1 bullish structure conflicted with bearish M15. Single TestClient observations including database access, M15 cold 606 ms and 31,004 bytes, M1 78,699 bytes. Phase 5 M1 page reduced from 1,061,113 to 192,928 bytes. No load or percentile claims.

M1 UTC examples on the same day include a bearish block proxy at 09:39 spanning 3590.59–3591.91, internal bearish BOS at 10:19 (3583.55 < 3584.94 − 0.210546), external bullish CHoCH at 10:32 (3587.42 > 3587.13 + 0.211972), buy-side rejection at 10:36 (3589.68 below 3589.73027) and bearish FVG at 10:49 spanning 3588.92–3589.13.

## Strict M1 ten-bar event study

Within each type and direction, accept the first event and reserve its close through ten subsequent bars. Skip overlaps and count remaining short tails as unresolved. Cross-group dependence remains. Frequency equals raw count divided by 298. Signed movement equals direction times close change divided by event ATR. MFE and MAE are positive magnitudes from subsequent extremes. Reaction averages bars to the first absolute one-ATR close among responders. Body is absolute event body in ATR. Rates measure zone contact, far-edge touch and structural close failure beyond the opposing buffer within the horizon.

Match each retained event to the latest unused earlier disjoint window in the same UTC six-hour bin with prior ATR within 20%. Delta is the paired mean difference. Controls can contain other event types. Approximate 95% limits use mean ± 1.96 × sqrt(B/(B−1) × sum of squared within-block residual totals)/n across B occupied 30-bar blocks. Suppress intervals below five blocks or for constant binary outcomes. Serial dependence can extend beyond blocks. Dashes indicate unavailable metrics.

|Event|Raw|Retained|Overlap|Unresolved|move|mfe|mae|body|reaction|
|---|---|---|---|---|---|---|---|---|---|
|BOS down|9|5|4|0|-0.974 (5) [-3.20, 1.25]|1.138 (5)|2.389 (5)|0.920 (5)|5.400 (5)|
|BOS up|1|1|0|0|-3.461 (1)|1.544 (1)|3.960 (1)|0.552 (1)|2.000 (1)|
|Block revisit down|8|5|3|0|0.751 (5)|1.871 (5)|1.678 (5)|1.332 (5)|4.600 (5)|
|Block revisit up|4|3|1|0|-1.322 (3)|0.914 (3)|3.144 (3)|0.915 (3)|5.667 (3)|
|CHoCH down|2|2|0|0|-0.418 (2)|1.195 (2)|1.205 (2)|1.347 (2)|9.000 (1)|
|CHoCH up|9|7|2|0|0.448 (7) [-1.44, 2.33]|2.161 (7)|1.832 (7)|1.225 (7)|3.571 (7)|
|Displacement down|17|12|5|0|0.313 (12) [-0.52, 1.14]|1.651 (12)|1.248 (12)|1.795 (12)|3.700 (10)|
|Displacement up|11|7|4|0|-0.861 (7) [-2.98, 1.26]|1.462 (7)|2.477 (7)|1.447 (7)|4.429 (7)|
|FVG down|36|15|19|2|0.099 (15) [-1.02, 1.22]|1.837 (15)|1.438 (15)|0.583 (15)|5.077 (13)|
|FVG revisit down|48|17|29|2|0.629 (17) [-0.22, 1.47]|2.013 (17)|1.439 (17)|0.643 (17)|3.500 (16)|
|FVG revisit up|41|16|24|1|-0.364 (16) [-1.27, 0.54]|1.603 (16)|1.754 (16)|0.692 (16)|3.938 (16)|
|FVG up|33|14|19|0|-0.884 (14) [-1.75, -0.02]|1.446 (14)|2.139 (14)|0.543 (14)|3.357 (14)|
|Retest down|7|5|2|0|0.723 (5) [-0.03, 1.48]|1.836 (5)|0.995 (5)|0.402 (5)|6.600 (5)|
|Retest up|9|6|3|0|0.405 (6) [-1.04, 1.85]|2.082 (6)|1.606 (6)|0.292 (6)|3.333 (6)|
|Sweep down|5|3|2|0|-0.262 (3)|1.353 (3)|2.299 (3)|0.110 (3)|3.333 (3)|
|Sweep up|13|8|5|0|0.361 (8) [-1.21, 1.93]|1.794 (8)|1.931 (8)|0.345 (8)|3.429 (7)|

|Event|Raw|Retained|Overlap|Unresolved|baseline|difference|revisited|filled|failed|
|---|---|---|---|---|---|---|---|---|---|
|BOS down|9|5|4|0|1.526 (5)|-2.499 (5) [-5.36, 0.36]|—|—|0.800 (5)|
|BOS up|1|1|0|0|-1.411 (1)|-2.050 (1)|—|—|1.000 (1)|
|Block revisit down|8|5|3|0|-0.323 (5)|1.074 (5)|—|—|—|
|Block revisit up|4|3|1|0|-1.441 (3)|0.119 (3)|—|—|—|
|CHoCH down|2|2|0|0|0.391 (2)|-0.809 (2)|—|—|0.500 (2)|
|CHoCH up|9|7|2|0|-0.615 (7)|1.063 (7) [-1.17, 3.30]|—|—|0.429 (7)|
|Displacement down|17|12|5|0|-0.240 (5)|0.580 (5) [-2.07, 3.23]|—|—|—|
|Displacement up|11|7|4|0|-0.883 (7)|0.023 (7) [-3.58, 3.63]|—|—|—|
|FVG down|36|15|19|2|-0.285 (3)|-1.933 (3)|0.733 (15)|0.600 (15)|—|
|FVG revisit down|48|17|29|2|0.883 (2)|1.378 (2)|—|—|—|
|FVG revisit up|41|16|24|1|0.415 (4)|-0.972 (4)|—|—|—|
|FVG up|33|14|19|0|-0.204 (6)|-1.756 (6) [-3.55, 0.04]|0.857 (14)|0.786 (14)|—|
|Retest down|7|5|2|0|-0.098 (5)|0.820 (5) [-1.09, 2.73]|—|—|—|
|Retest up|9|6|3|0|0.975 (6)|-0.570 (6) [-2.22, 1.09]|—|—|—|
|Sweep down|5|3|2|0|-1.556 (3)|1.294 (3)|—|—|—|
|Sweep up|13|8|5|0|-1.311 (6)|2.661 (6) [1.59, 3.73]|—|—|—|

Parentheses show sample counts. Brackets show movement and paired difference intervals when available. Full metric intervals are available via the evaluation endpoint. These small descriptive samples cannot establish forecast probabilities.

**Interview — Why keep failure records?** Removing them would condition the sample on later outcomes.

**Viva — Does removing overlaps ensure independence?** No. Adjacent windows can share a volatility regime.

## Regression checks

273 pytest checks passed in 10.19 s with a Starlette TestClient deprecation warning. Production frontend build succeeded. 11 browser tests passed in 12.5 s. Chrome checks included the historical BOS inspector, stepping to 10:51 UTC, insufficient H4 and a 390 px mobile viewport. These results cover deterministic fixtures and selected local observations. They do not certify every parameter combination or device.
