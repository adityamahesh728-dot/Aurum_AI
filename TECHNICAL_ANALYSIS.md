# Technical Intelligence

Open [Technical Intelligence](http://127.0.0.1:5173/#technical) after starting the configured workspace with `./start.sh`. M15 is the initial view. Select another frame to change the focus of the narrative and chart. The matrix always shares a single UTC cutoff. The chart uses opening timestamps on the horizontal axis and reports the exclusive close time on hover. Enable a study with its button. The three panes use one chart, sharing the horizontal scale and crosshair. The bands use SMA20 as their center, which can be toggled separately. A dash means unavailable.

## Why the clock matters

An M15 bar opened at 14:15 becomes eligible at 14:30 UTC. At 14:29:59 its eventual high and low are still unknown. Each query limits every timeframe by closed_at independently. Set **As of UTC** to review a historical minute or **Current** to return to the stream. Historical queries simulate market time and include later repairs to the database. They do not reconstruct when an operator originally received the file.

The technical service reads closed, real, broker-scoped records only. Neither preview CSVs, synthetic fixtures, provisional quote snapshots nor replay state enter these calculations. The separate replay UI unmounts the technical view. A feed outage suppresses current prose. Last confirmed numeric observations remain visible with a timestamp and status. Historical review is available independently of feed health.

## Continuity policy

Starting at the most recent eligible close, the service pages backwards until it encounters an uncovered scheduled minute. Scheduled closures can be crossed. An unresolved gap discards the older prefix for calculation and resets every recursive seed, swing and event. This conservative choice can leave too few bars to calculate H1 or H4 studies despite substantial total database counts. An unverified midnight hour is sufficient to cause a reset. No missing prices are inserted. An overdue selected bar suppresses current prose after a 15-second publication allowance.

## HTTP interface

Use GET /api/technical with optional frame (M1, M5, M15, H1, H4) and as_of (integer UTC epoch seconds, never in the future). The default response combines the following read-only projections. Append the projection to the base path.

| Projection | Returned information |
|---|---|
| values | Last eligible OHLC, tick volume, indicator values and availability times |
| series | Last 500 points in the uninterrupted run, ascending |
| trend | Direction, strength, signed evidence and sum |
| regime | Classification and rule explanation |
| matrix | Latest completed evidence per eligible timeframe |
| events | Most recent 100 confirmations in the run, ordered by confirmation |
| fibonacci | Selected pivots, confirmation times, levels and retracement direction |
| interpretation | Descriptive summary or null when current conditions fail the health gate |

For earlier history, move as_of to the opening second of the oldest returned bar. Calculations seed from the full contiguous prefix before truncating the response. Values are unrounded for rule evaluation apart from numeric serialization. Labels use display rounding. Time and end are UTC seconds.

## Engineering design

- indicators.py computes trailing pandas series. rules.py consumes chronological points and stores the origin and availability of a pivot separately. api.py handles provenance, database cutoffs, caching and response gates.
- Stream events identify new M1 closures or health changes. Only these changes, a new selection or a reconnect trigger analysis fetches. The cache holds up to 40 study results, keyed by database engine, broker, calendar, frame, eligible count, latest close and configuration. Inserts including backfills change the key. Restart after manual in-place corrections. Health checks remain outside the cache.
- The UI aborts old requests on switches, disables the live subscription for historical cutoffs and uses a five-second stream watchdog. The timeline uses a stable frame, confirmation instant and event name to identify an occurrence. There is no notification delivery service.
- See [formulas](INDICATOR_FORMULAS.md), [rules](MARKET_REGIMES.md) and [validation](INDICATOR_VALIDATION.md). These features report observations only. No strategy, probability model, recommendation, paid API or execution component is involved.

## Phase 3.1 extension

The continuity rule above describes strict mode. [Research mode](PHASE_3_1.md) admits only the specified recurring midnight pattern. The API exposes mode, signal, availability, bridged and last_gap. Cache identity includes the mode and signal smoothing. H4 bars are never synthesized.
