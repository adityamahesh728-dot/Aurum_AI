# Market snapshot intel-1

```
PostgreSQL → scoped closed rows through cutoff → Phase 3 continuity and indicators
      │                                          ↓
      │                                  Phase 4 bands and pivots
      │                                          ↓
      │                                  Phase 5 pattern lifecycle
      │                                          ↓
      │                                  S6.5 structural replay
      │                                          ↓
      └→ trailing spread sample       matrix → levels → briefing and scenarios
MT5 worker → local quote → SSE → header         ↓
                                  close change → refresh snapshot
```

GET /api/intelligence/snapshot returns JSON. An example request is `/api/intelligence/snapshot?frame=M15&mode=strict&as_of=1797936600&minutes=15&offset=0&limit=20`.

|Parameter|Contract|
|---|---|
|frame|M1, M5, M15 default, H1 or eligible H4|
|mode|strict default or research|
|as_of|Optional past UTC epoch seconds. Omission requests current data|
|minutes|5, 15, 60 default or 240|
|offset, limit|Zero-based event offset, default page 20, maximum 100|

Invalid frames, future dates and MetaQuotes protected cutoffs return 422. Unconfigured storage returns 503. The existing scope excludes synthetic, incomplete and protected rows. Historical requests omit live observations with quote=null and status=HISTORICAL. A selected timestamp is a market-time reconstruction from the present verified archive. It cannot recreate earlier ingestion delays.

- schema, mode, frame, as_of, session and status identify the view. quote has its own tick and age. broker_zone requires the recognized MetaQuotes-Demo profile. Session means configured calendar state.
- latest contains the last closed OHLC and volume. change is 100 × (close / preceding eligible close − 1). bars contains up to 240 rows. marks contains up to 70 recent supported chart events. areas and fibonacci reflect the selected range and current proxy states.
- matrix uses the five frame-specific close times under one PostgreSQL repeatable read. Structure direction uses internal structure. Unavailable or overdue observations are excluded from alignment. Phase 3 technical classification uses the structural trend as context. ATR percentile at or above 90 is high, at or below 10 is low. MACD Δ is the histogram. A sign change is identified separately from absolute magnitude.
- levels reuses Phase 4 DBSCAN, lifecycle, strength and overlap suppression. Distance = max(0, lower − close, close − upper). Divide by selected ATR when positive. At most three eligible bands per side. Active patterns sort by confirmation, quality then detection time.
- warnings include missing history, continuity exceptions, research uncertainty, conflicts, overdue data, elevated ATR and proximity within 0.25 ATR. For the recognized profile, spread above twice the positive median of 60 completed M1 spreads converted at 0.01 USD per point is flagged. Bar spreads are only a proxy for instantaneous quotes.
- brief, scenarios, priority, timeline and total are descriptive. news and prediction remain null. forecast_schema describes forecast-1, including model version, prediction timestamp, bar horizon, optional directional probability, strategy ranking, expected historical outcome, calibration, feature availability and uncertainty. No labels, inference or training are generated.

## Historical initialization

S6.5 removes the Phase 6 fixed 512-slot reset. Page backwards in batches of 1,500 to the last blocking continuity break or start of eligible data. Strict preserves only verified closures. Research can bridge the existing narrowly defined unverified midnight pattern. Structure API drawings remain capped at 512. Never substitute this drawing window for analytical history.

Cache exact serialized inputs by broker, mode, timeframe and immutable settings for segments through 2,000 rows. Larger runs avoid the 28-entry result LRU. Versioned engine state accepts exact prefix appends only. Copy mutable lifecycle state, share immutable prior events, and advance subsequent bars. Indicator arrays and contextual studies are rebuilt on changed inputs, with Phase 5 detector prefix reuse. Changed data or shorter replay triggers reconstruction. SSE quotes update independently. Refresh on a new M1 close, health transition or explicit request. Abort superseded browser reads.

At 2026-12-22 10:50 UTC the old strict M1 window had 298 bars. The full eligible segment contained 710. Extending the chronological prefix through 298, 512, 513 and 710 bars yielded 848, 1530, 1537 and 2133 records respectively. Clearing both replay and detector caches and recomputing all 710 produced equal event lists, structural layers and patterns. The first 298 bars of this test differ from the old trailing 298. Prior validation statistics remain version-specific.

**Limitation.** The query page and chart sizes are bounded. Total cold computation and memory still grow with continuous history, particularly in research mode. A full annual research replay was not benchmarked. Very old events require the matching as-of query or a separately saved snapshot. State is process-local.

**Viva — Why compare prefixes instead of trusting the final timestamp?** A corrected or backfilled earlier candle can change downstream levels while preserving the most recent close time.
