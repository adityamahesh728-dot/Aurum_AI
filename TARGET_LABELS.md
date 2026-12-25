# Y7.2 • Gross price-path labels

Configured by Targets in schema.py. t is the prediction close, C its price, A the already known ATR14. The earliest observation for entry is the adjacent next candle open. All paths are cut at the first discontinuity. Each record stores frame, mode, config, target, prediction, entry, window_start, horizon, horizon_end, outcome, version, ambiguity, quality, cost and value. Outcome is the actual last informative close or censoring point. A censored record without an entry has no executable interpretation.

|Target|Default definition|
|---|---|
|Direction|For h = 1, 4, 8, 16 compute (C[t+h] − C)/C. UP above 0.0005, DOWN below −0.0005, otherwise NEUTRAL. Full horizon required.|
|Long / short|Let E be next open and s = +1 or −1. Find the first s(price − E) ≥ 2A or ≤ −A within 16 bars. TARGET_FIRST, STOP_FIRST, TIMEOUT, AMBIGUOUS or CENSORED.|
|Plus / minus one|For each h independently, HIT at high ≥ 1.01C or low ≤ 0.99C respectively. Otherwise MISS on a complete path. Both labels can hit.|
|Breakout|At an internal confirmed break use frozen side and level. A close through the opposite 0.15A buffer fails. A directional close at least A beyond C continues. A prior later-bar touch of the broken level changes continuation to retest continuation.|
|Support / resistance|Only for a prediction close inside the corresponding nearest band. A close more than A beyond the favorable edge rejects. If a prior adverse close exceeded the opposite edge by 0.15A, record failed breakthrough instead. A retained adverse break without that recovery at full horizon is a breakthrough.|
|Volatility|Square root of the sum of squared successive future log returns, starting at C. Unannualized, per horizon.|

An event with no applicable starting state produces no event-specific row. An observed full event path without a decision is UNRESOLVED. Missing ATR for a barrier or an insufficient path without an earlier decisive event is CENSORED. Censored nominal horizon ends are bookkeeping only. Purge using actual resolved timestamps.

Example with E=100 and A=1, the long thresholds are 102 and 99. A bar with high 103 and low 98 can hit either first. Test the open first. Then inspect a complete adjacent M1 sequence only when its OHLC reconstructs the parent. If 99 appears first, record STOP_FIRST at that M1 close. A simultaneous M1 crossing or incomplete constituent path stays ambiguous. Never assign a target-first tie.

No bid/ask execution reconstruction, leverage, account returns, fees or slippage are included. The configurable neutral band is an engineering convention. Do not tune it using evaluation outcomes.

**Viva — Can the next open enter features?** No. It is available to the separate path simulation after the prediction only.
