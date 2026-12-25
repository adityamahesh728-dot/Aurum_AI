# S9.1 rule book

The frozen dataclasses in backend/app/strategies/registry.py define parameters, including thresholds, opening clocks and weights. A change requires a new version, separate ledger and fresh validation. Upstream Phase 3–6 detector parameters retain their own definitions. The numerical illustrations in this table are synthetic. See STRATEGY_VALIDATION.md for historical examples.

For bullish tests take s = +1 and for bearish tests take s = −1. A directional move from x to y is s(y − x). Mirror highs with lows, upper with lower, support with resistance and bottoms with tops. A is ATR14. Body is s(close − open)/A. Directional close requires body > 0, displacement ≥ 0.45 and positive impulse means s × MACD histogram > 0. Weak ADX14 is below 20. Stack means s(EMA20 − EMA50) > 0. Rising in the checklist means positive signed EMA20 slope. All rows require the common quality and opposition checks in STRATEGY_SCORING.md.

The structural stop is the adverse extreme of the latest three bars including confirmation, extended 0.1A in the adverse direction. Rejection and area rules use the far edge of the tested band or area with the same buffer. A close at or through that stop invalidates the observation. Expiry is eight nominal intervals. Each example assumes A = 1 and passing common gates. An adverse three-bar low of 99 gives 98.90 for the default bullish invalidation.

T admits aligned trend or expansion. B adds compression, range and transition. R admits the B set except expansion. M admits only range or compression. Trend rules also require aligned structure and signed MACD. Optional evidence cannot replace any listed check.

| Setup and purpose | Context and required geometry | Confirmation and synthetic illustration | Typical failure |
|---|---|---|---|
| Trend pullback · continuation near value | T, stack, adverse extreme within 0.25A of EMA20 and close back on trend side | Directional close ≥0.45A from adverse extreme and positive impulse. EMA 100, low 99.9, close 100.6 | Deep retracement |
| EMA continuation · recross | T, stack and rising EMA20 | Prior close on adverse side of prior EMA20 or equal, current close beyond current EMA20 with impulse. 99.9 to 100.4 across 100 | Flat average |
| Momentum continuation · acceleration | T, ADX ≥20 and rising EMA20 | Displacement and impulse beyond prior extreme. Open 100, prior bar high 100.4, close 100.6 | Wick only |
| Breakout and retest · acceptance | B, repeated edge and preceding close beyond 0.1A buffer | Current adverse extreme within 0.25A and close beyond buffer with impulse. Edge 100, prior 100.4, low 100.1, close 100.5 | Skipped retest or failed close |
| Triangle breakout · contraction release | B, pre-detected active Phase 5 triangle and contracting ranges | Native pattern confirmation on this close with displacement. Upper edge 100, open 99.9, close 100.7 | Apex expiry |
| Range breakout · leave balance | B, repeated edge and contracting ranges | Prior close inside buffered threshold, current close outside with displacement. 100 edge, 100.6 close from 100 | Thin activity |
| S/R rejection · defend established level | R, confirmed swing sequence and active band with ≥2 touches confirmed by bar open | Intersect and close beyond near edge with directional rejection ≥0.45A. Band 99–100, low 99.8, close 100.5, stop 98.9 | Role change |
| Double bottom/top · reverse extremes | R, active pre-detected Phase 5 double and confirmed swing sequence | Directional close on Phase 5 buffered neckline confirmation. Neck 100, close 100.6 | Second extreme without break |
| Structural reversal · transition | R, signed CHoCH in last eight intervals | Later same-side BOS on current directional close. CHoCH at 99, BOS at 101 | CHoCH alone |
| Bollinger reversion · return inside | M, weak ADX, prior close outside prior band | Directional re-entry with SMA20 still ahead. Lower 99, previous 98.8, close 99.5, mean 100 | Persistent trend or mean already passed |
| Sweep reversal · reclaim proxy | R, Phase 6 sweep with original penetration ≥0.1A and reclaimed close | Linked subsequent displacement and later same-side BOS or CHoCH within window. Dip to 99.8 through 100, reclaim 100.2, break 101 | Unlinked displacement |
| Fair value gap · revisit imbalance | B, same-side active FVG aged 1–30 bars, inside first visit and fill <1 | Directional close beyond midpoint. 99–100 gap, close 99.7, stop 98.9 | Full fill |
| Order block · revisit origin | B, same-side Phase 6 block aged 1–30 bars, inside first visit and fill <1 | Directional close beyond midpoint. 100–102 block, close 101.4, stop 99.9 | Prior mitigation |
| London breakout · opening range | B, verified 08:00–08:30 Europe/London | Cross from inside to >0.1A beyond high with displacement by 11:00 local. High 100, open 100, close 100.6 | UK holiday |
| New York breakout · opening range | B, verified 09:30–10:00 America/New_York | Same rule by 12:30 local. High 101, open 101, close 101.6 | US interruption or DST mismatch |

Range and retest edges use the directional extreme of 20 completed bars excluding the latest two. Two reactions must fall within 0.25A, separated by at least three indices and an intervening departure. Contraction compares summed ranges of the final five against the first five. Only the retest rule requires an immediate next-bar revisit. A failed return crosses back inside the raw edge. Tick surge means relative volume above one. Divergence is a five-bar opposing signed price change and supportive RSI change. These proxies cannot identify participants or orders.

Session windows are research conventions. M1, M5 and M15 require exact local opening alignment, DST-aware UTC conversion and uninterrupted coverage. Other rules also accept H1 and eligible H4. D1 remains gated.

**Viva — Why exclude two bars?** Both the breakout and its possible retest must be compared with an earlier boundary. Including either could move the threshold after the event.
