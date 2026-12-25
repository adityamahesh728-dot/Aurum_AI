# XAUUSD support and resistance

Run `./start.sh` and open [Support & Resistance](http://127.0.0.1:5173/#zones). The default is strict M15 with DBSCAN. Green bands represent support, red bands resistance and dashed amber bands suspended roles. Click a band, a nearest-level card or a table row to inspect evidence. The table retains overlapping identities. The chart initially draws at most six nearby bands plus a selection. Toggle **All zones** to expand the display.

The price basis is always the last completed close of the selected frame. One UTC cutoff governs all five frames. More recent M1 evidence may exist after the displayed M15 close, up to the cutoff. Do not interpret the distance as a live bid or ask. The freshness label measures tick age. Current prose is withheld for unhealthy feeds or an overdue selection. Historical prose is explicitly labelled. The app makes no recommendations.

## Workflow

- Choose strict or explicitly opt into the observed-bar research exception described in [Phase 3.1](PHASE_3_1.md). A reset or bridge is reported by frame. No provisional, staged, D1 or synthetic rows enter the service.
- Use Sensitivity to change pivot windows, proximity, prominence and touches. Results are separate experiments. The controls do not optimize a strategy.
- Replay UTC sets a historical information boundary. Next, Back and Play move in nominal frame minutes. Closed periods can therefore repeat the last eligible bar. Current clears the cutoff. A cutoff cannot pass the present. Replay stops the live subscription.
- Save snapshot archives a server-calculated historical result in PostgreSQL. Keep the resulting link for exact retrieval. Rerunning a cutoff without archiving uses the currently verified history, including any subsequently authorized repairs. Calculations simulate market availability by close time rather than latency of original ingestion.

## API and storage

GET /api/zones returns the combined report. Use frame, mode, as_of (UTC seconds), method (dbscan or distance), left, right, epsilon, touches and prominence. The same options apply to these projections.

| Path suffix | Contents |
|---|---|
| active | Unexpired bands and tracked retests, distances and components |
| nearest | Up to three IDs per role and strongest nearby ID |
| details, history, strength | Pass zone_id with matching parameters. History includes transitions. Strength requires an active scored band. |
| confluence | Same-role frames and geometrically overlapping IDs |
| events, breakouts | Latest 150 transitions across frames and filtered break records from that window |
| swings | Latest 100 confirmed pivots in the selected frame |
| references | Mathematical and calendar reference levels |
| interpretation | Evidence-linked text or null |
| evaluation | Descriptive results for both algorithms |

POST /api/zones/archive with historical query parameters computes a snapshot. Migration 40a001 adds zone_snapshots with a SHA-256 primary key over canonical JSON, broker name and compressed payload. GET /api/zones/archive/{version} returns the stored result under an explicit archived flag. Treat its status as historical. Saving is opt-in. An archive is never a candle source. There is no automatic purge.

The service reuses SQLAlchemy, the technical analysis cutoff and the broker-scoped candle key. Per-process caches retain ten input runs and 24 method results. Keys include engine, broker, calendar, frame, continuity mode, last eligible close, sample count and, for clustering, sensitivity and method. SSE drives refresh on closed M1 changes or status changes. A new bar replays the affected run. Cold research requests can take several seconds. Restart after in-place source corrections.

## Viva questions

**Why use bands?** Several independent extremes can be close without sharing one exact price. ATR gives a scale for that separation.

**Why can cards be empty?** A valid band needs enough separated reactions, a valid role and a position on the appropriate side of the close. Filling empty slots would invent evidence.

**Why keep an archive?** Later corrections can change reconstructed history. An explicit archive keeps the original calculated report available.

See [detection](ZONE_DETECTION.md), [scoring](ZONE_SCORING.md) and [validation](ZONE_VALIDATION.md).
