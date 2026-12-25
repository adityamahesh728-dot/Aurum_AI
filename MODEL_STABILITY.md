# Regime and model stability

The original Phase 3 classifier and X7.1 features are unchanged. R83 reason codes annotate the existing output. The strict classifier needs ADX, both rolling percentile ranks and a direction based on price, EMA alignment, slope, DI and histogram. Its 50-value bandwidth rank needs the preceding 20-bar band warm-up. The first rank therefore requires bar 69. Phase 7 resets each contiguous segment. Core eligibility starts at bar 15, leaving 54 eligible rows before the rank in each long sequence. On nine validation sequences this accounts for 486 rows.

The stored squeeze field is present exactly when the bandwidth rank exists, including a valid zero. Missing squeeze is a proxy for unavailable rank. Other overlapping missing inputs were ATR percentile 432, EMA alignment 315, histogram 171, ADX 117, slope 54 and EMA20 distance 45. Higher frames are outside this classifier. H1 as-of support clocks were present on all 630 validation rows, though individual H1 features can be uninitialized.

| R83 code | Rows | Rule in priority order |
|---|---:|---|
| INSUFFICIENT_DATA |486| Missing required original input |
| CLASSIFIED_REGIME |94| Existing named regime |
| CONFLICTING_EVIDENCE |22| Both signs among technical votes |
| TRANSITIONAL_MARKET |17| Remaining uncertain observations with 20 ≤ ADX < 25 |
| UNCERTAIN_REGIME |11| Other complete rows outside the named thresholds |

The last three codes partition the 50 fully initialized uncertain rows. The classifier requires joint strength, structure and direction for trends or joint volatility criteria. These diagnostics cannot prove that a market was genuinely transitional or ambiguous. No thresholds were tuned.

| Published timeframe | Core rows | Classified | Coverage |
|---|---:|---:|---:|
| M1 |28,283|16,098|56.92%|
| M5 |5,410|2,695|49.82%|
| M15 |1,598|259|16.21%|
| H1 |167|0|0%|
| H4 |0|0|Unavailable|

D1 remains restricted. Original expanding validation metrics by sequence, regime, ATR percentile band and pattern state are stored in the registry. Overconfident error frequency counts all rows where confidence ≥0.60 and the top class was wrong. Volatility bands use ≤20 and ≥80, with unavailable ranks separate.

## Pattern-only evidence

Extra E loss was 1.01436 versus 1.01470 frequency. The difference reversed in fold one. Its 95% paired interval from Phase 8.2 spans zero. Observed fold losses were 1.0368, 0.9869 and 1.0194. It predicted no neutral top classes, with UP recall 58.37%, DOWN 42.81% and NEUTRAL 0%. Among 536 uncertain rows loss was 1.00181 versus frequency 1.0021. Rare regimes have insufficient support.

609 rows had active pattern evidence. The top pattern had the confirmation flag on 426, with 183 other active states and 21 absent. Corresponding losses were 1.0167, 1.0036 and 1.0601. The Phase 7 capture permits candidates and applies only changes at the observed close. Detection and state clocks did not exceed prediction clocks. There were no duplicate prediction timestamps, but just 192 distinct type/detection-clock pairs. These are proxies, not unique independently confirmed events. Persistent patterns repeat across rows. Mean absolute probability contributions were 0.00656 for bias, 0.00651 for quality and 0.00322 for count. No evidence justifies promotion.

**Viva — Why can a valid feature row lack a regime?** The core feature warm-up is shorter than the rank lookback.

**Interview — How is temporal consistency assessed?** Compare ordered block loss, variability, class distributions and rank correlations across shared columns. A stable ranking does not ensure useful scores.


## Across-fold variability of original forecasts

| Model | SD accuracy | SD loss | SD Brier | Window loss 1 / 2 / 3 | Confident error fractions |
| --- | --- | --- | --- | --- | --- |
| frequency | 0.03237 | 0.01944 | 0.01017 | 1.03422 / 0.98818 / 1.02169 | 0.00000 / 0.00000 / 0.00000 |
| Cat-G | 0.02344 | 0.00474 | 0.00582 | 1.03207 / 1.03011 / 1.02118 | 0.01429 / 0.00476 / 0.00000 |
| Extra-E | 0.03675 | 0.02070 | 0.01044 | 1.03680 / 0.98686 / 1.01941 | 0.00000 / 0.00000 / 0.00000 |
| Extra-G | 0.01166 | 0.02733 | 0.01710 | 1.05424 / 0.98766 / 1.01496 | 0.00000 / 0.00000 / 0.00000 |
| Hist-G | 0.01571 | 0.00590 | 0.00499 | 1.03811 / 1.03539 / 1.02446 | 0.00000 / 0.07143 / 0.00000 |
| LGB-G | 0.02722 | 0.00620 | 0.00475 | 1.03351 / 1.03793 / 1.02314 | 0.00000 / 0.07619 / 0.00000 |
| LR | 0.01782 | 0.10167 | 0.06000 | 1.23137 / 0.98234 / 1.10871 | 0.31429 / 0.07143 / 0.15714 |
| RF-G | 0.02141 | 0.01299 | 0.00651 | 1.03232 / 1.00184 / 1.02501 | 0.00000 / 0.00000 / 0.00000 |
| XGB-G | 0.03367 | 0.00440 | 0.00426 | 1.02862 / 1.03272 / 1.02204 | 0.00000 / 0.08095 / 0.00000 |
