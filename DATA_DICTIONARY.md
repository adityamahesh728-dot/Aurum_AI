# Data dictionary

## Persistent candles

| Column | Meaning |
|---|---|
| symbol | Canonical XAUUSD. Exact terminal suffix checked before normalization. |
| broker | Configured MT5 server identifier. No login or password. |
| timeframe | M1 from the file, or M5, M15, H1, H4, D1 derived from M1. |
| timestamp_utc | UTC opening instant of the first expected tradable minute. |
| open, high, low, close | Positive quote prices, NUMERIC(16,6). JSON prices are numbers. |
| tick_volume, real_volume | Nonnegative integer source counts, summed independently. Broker-supplied zero retained. |
| spread | Candle spread in terminal points. Real MetaQuotes-Demo M5, M15, H1 and H4 use minimum M1 spread. Other enabled derived periods retain last M1 spread. |
| data_source | mt5 or fixture. Derived bars retain the origin. |
| ingestion_time | UTC import batch start, separate from historical event time. |
| closed_at | Exclusive end of last expected minute. Replay availability in market time. |
| is_closed | Always true in historical storage. |
| is_synthetic | Boolean provenance partition, constrained to match data_source. |

The composite primary key indexes broker, is_synthetic, timeframe and timestamp_utc. The instrument is fixed by a database constraint. Each profile uses a single broker symbol mapping. PostgreSQL stores timezone-aware instants and the API normalizes times to UTC. The raw broker timestamp remains in archived files.

## Files and monitoring

Terminal UTF-8 CSV headers in order

```text
broker,symbol,server_time,open,high,low,close,tick_volume,real_volume,spread,is_closed
broker,symbol,server_time,bid,ask,spread,heartbeat_utc,connected
```

server_time uses YYYY.MM.DD HH:MM:SS. Flags use 0 or 1. Fixture batches require a final source column equal to synthetic and are rejected by the MT5 path. The worker trusts the local terminal directory. Do not put untrusted files there.

quotes holds the last heartbeat per broker, terminal connection flag, UTC tick_time and bid, ask and spread in **price units**. A disconnect clears prices. heartbeat_utc in the file is Unix seconds. imports records filename, broker, provenance, UTC event time, status, inserted and duplicate M1 counts and rejection reason. Archive filenames carry a processing-time prefix.

## HTTP contract

GET endpoints under /api accept UTC Unix seconds for start and end. Start is inclusive, end exclusive. frame defaults to M1. synthetic defaults to false and must be set explicitly for fixtures. Time strings in responses use ISO UTC. Chart time is Unix seconds.

| Route | Result |
|---|---|
| /candles | start, end, frame, synthetic and limit (1–5000). Pass next_start as the next start until null. Only bars ending by the cutoff. |
| /replay | Same interval, one bar only. Optional as_of Unix seconds caps closed_at. Advance start to previous time plus one second. Null bar ends the stream. |
| /timeframes | Supported frame names and nominal minute widths. |
| /price and /feed | Latest MT5 quote, tick age, heartbeat, status, connection and pending file count. No synthetic feed. |
| /quality | start and end on minute boundaries, maximum 31 days. Always evaluates M1. |
| /stats | Stored count and first and last opens for frame and provenance. |
| /imports | Newest batches first. Pass before equal to the last id for another page. limit defaults to 20. |
| /demo and POST /import | Phase 1 generated and uploaded previews. No persistence. |

The dashboard's Through date includes that entire UTC day. Historical replay uses market close time, not the later time a file arrived. It cannot reconstruct the original knowledge of delayed or revised history. Use versioned availability records before any future as-received research.

## Native broker-time archive

Migration 88ff846c6633 adds native_m1 keyed by broker, symbol, timeframe and broker_time (timestamp without time zone). The native tab-separated <DATE>, <TIME>, <OPEN>, <HIGH>, <LOW>, <CLOSE>, <TICKVOL>, <VOL>, <SPREAD> columns retain decimal prices, integer counts and broker points. Server, symbol and timeframe are explicit CLI metadata. UTF-8 with optional BOM and BOM-marked UTF-16 are supported. file_sha256 and source_row identify the original observation. verified_utc and verification remain null until promotion. The original raw file remains unchanged.

GET /api/native reads the configured broker's full M1 archive and returns brokerTime strings, summary counts and all gap intervals. live is always false. The preview uses ordinal keys for chart spacing and renders the original clock labels. Source instants are absent until verified. This full-archive preview is sized for this export, not streaming or multi-year paging. The standard /api/candles and /api/replay endpoints remain restricted to canonical history.

For the December 2026 diagnostic review, verification.diagnostic_review in the stored JSON marks the terminal-reconciled batch. Native OHLCV remains raw. The archive endpoint adds frames, session_coverage and correction, and renders the replacement in bars. The final mapping references the completed canonical observation. Native broker_time 09:21 maps to 07:21 UTC on December 21. The last CSV close of 3647.24 remains auditable against the terminal close of 3649.88.

### Stream migration 23b011

quotes.received records worker receipt time. quotes.forming holds a replaceable provisional snapshot, excluded from candle history. The stream uses Unix seconds in UTC. Tick age measures elapsed seconds since the broker tick. Quote spread is ask minus bid in USD. Historical spread is in broker points. Native H4 and reference-only D1 matched the minimum component spread. D1 remains withheld.

### Reliability fields

GET /api/reliability returns last_import in UTC for the latest positive verified insertion, duplicates for skipped inputs, stored_duplicates for repeated frame timestamps, missing for the 24-hour scheduled M1 window, through for its exclusive end, exporter for heartbeat freshness, native for availability of a current MT5 provisional bar and frames for closed counts. The journal records the latest closed boundary in last_close. A zero-length Saturday session remains ambiguous.

GET /api/technical returns real completed analysis only. Point time is the opening epoch second and end is the closing epoch second. Event time is confirmation. Percentile fields use a 0–100 rank scale. Null marks unavailable studies. See [formula definitions](INDICATOR_FORMULAS.md).
