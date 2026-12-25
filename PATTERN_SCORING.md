# Heuristic pattern quality

P5.1 uses deterministic components. A high score describes agreement with the selected rules. It has no calibrated relationship to future return. A failed pattern can retain a high historical score.

| Group | Component | Weight | Fraction |
|---|---|---:|---|
| Structural | Fit | 25 | Positive part of 1 minus normalized error divided by effective tolerance |
| Structural | Pivots | 15 | Minimum of 1 and independent contacts / 5 |
| Structural | Structure | 15 | Reversal leg symmetry, rounding R² or 1 for passing the discrete rule |
| Context | Trend | 10 | Signed preceding displacement in ATR clipped to [0,1] |
| Context | Zones | 10 | Maximum positive part of 1 minus nearest distance in ATR |
| Context | Momentum | 10 | 1 for MACD histogram aligned with bias, otherwise 0 |
| Context | Ticks | 5 | Relative activity divided by 1.5, capped at 1 |
| Lifecycle | Confirmation | 10 | 1 from the first qualifying later close, otherwise 0 |

Line error is maximum residual in ATR. Reversals use outer-extremum error in ATR. Rounding uses 1−R². Tolerance is max(configured ATR fraction, two points divided by ATR). Reversals and directional candle descriptions except Marubozu prefer a prior opposing move. Continuations prefer a prior aligned move. Tick activity compares current volume with the preceding 20-bar mean. It does not measure centralized physical volume.

For each available component compute 100 × weight × fraction / sum of available weights. Round components to three decimals, then round their sum to the nearest integer. Weak covers 0–39, Moderate 40–59, Strong 60–79 and Very strong 80–100. Missing inputs have null points and null possible weight. Candles omit fitted geometry and independent pivots. Neutral bias omits signed trend and momentum. Absent zones omit that component. A score with sparse evidence can look strong, so inspect available components.

At detection, reduce Phase 4 DBSCAN events through the relevant close. Exclude expired, invalidated and suspended zones. Record nearest role-compatible levels, edge overlaps (including the neckline), reaction counts, distance and proximity within half an ATR. At confirmation capture another snapshot, check for a same-close zone break touching an edge and flag the next obstacle within one ATR. Future events cannot change either snapshot. No privileged zone-strength threshold is assumed.

**Viva — Why separate confirmation?** The detection score is available before the later break. The timeline records both quality values. Using the later value as a detection feature would leak future evidence.
