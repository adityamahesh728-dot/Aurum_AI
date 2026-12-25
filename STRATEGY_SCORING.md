# Rule alignment score

S9.1 assigns fixed points once per component. A missing optional input contributes zero and appears as a dash when unavailable. Scores never determine mandatory eligibility and have no probability, win-rate or profitability interpretation.

| Component | Points | Test |
|---|---:|---|
| Regime |20| Family admits current classification |
| Structure |20| Selected internal direction matches |
| Geometry |15| All geometry gates satisfied |
| Zone |15| Observed opposing edge at least 0.5 ATR away |
| Momentum |10| Trend and area rules use MACD sign, breakout and session use tick surge, reversal, bands and sweep use divergence |
| Volatility |10| Available ATR rank below 95 |
| Higher frame |10| At least one available higher direction and all agree |

No additive votes for repeated touches, multiple higher frames or multiple correlated moving averages. Components may still be statistically dependent. A 60 can be eligible while a 90 lacks a trigger. Rank is descriptive only.

S9 priority is insufficient core history, strong ADX with opposing slope and structure, range/ATR ≥2 expansion, ATR percentile ≤20 compression, pending transition, ADX <20 range, then structural trend or transition. The original Phase 3 classifier remains visible. R84.1 stays experimental in the Lab.

Require a closed, timely prefix, at least 22 rows, initialized ATR, RSI, ADX, MACD histogram, EMA20 slope, relative volume, applicable strategy evidence and a recognized spread baseline. Missing mandatory evidence blocks. Reject partial intervals in the trailing window, stale current feed, spread over twice the 60-minute median, activity below 0.35 or ATR rank ≥95. Historical spread uses the latest scoped M1 bar in dollars at 0.01 per point. Missing rank or higher direction earns no points. Opposite structure, conflicting higher directions, unsuitable regime, adverse distance outside (0,3] ATR or known opposing room below max(0.5 ATR, spread) prevent confirmation. Unknown room leaves structural target and ratio unavailable.

**Viva — Why avoid rescaling missing components?** Rescaling could reward incomplete evidence and obscure differences between frames.
