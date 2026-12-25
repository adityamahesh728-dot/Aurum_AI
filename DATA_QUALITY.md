# Data quality and feed health

## Admission

The importer validates exact ordered headers, broker, suffix, local-to-UTC mapping, minute alignment, session membership, strictly increasing times, completed minute, closed flag, positive prices, OHLC envelope, integer nonnegative volumes and spread. A malformed record rejects its entire batch. Identical previously stored records increment duplicates. Conflicting values roll back the batch. Within-file duplicates reject the file. The audit counts rejected files by first error, not every bad row.

An M1 gap prevents publication of any dependent bucket until repaired. Each expected minute contributes exactly once. First open, maximum high, minimum low, last close and separate sums of both volume fields are computed over the broker grid. Scheduled breaks are excluded. A shortened final session bucket is valid only after every scheduled minute is present and closed.

## Report interpretation

- Expected counts elapsed, scheduled M1 minutes in the requested interval. Observed counts stored M1 rows. Missing is the set difference. Coverage equals 100 times (expected minus missing) divided by expected, or null for an empty schedule.
- Consecutive missing minutes form unexpected gaps. A gap indicates absent records, which may reflect no ticks, missing exports or misconfiguration. Investigate before relying on history.
- Excluded local Saturday and Sunday minutes count as weekend closures. Other excluded minutes count as session closures. Trading windows override weekend assumptions. The current unfinished scheduled minute is counted separately. Future time contributes nothing.
- Spikes flag a high or low at least 2% from the previous observed close. The first row uses its open. Session jumps can trigger this simple review heuristic. Rows remain unchanged. The report shows the first 20 gap and spike examples.
- Duplicate totals and rejected file counts are all-time by broker and provenance. The feed status is current. Neither is a historical measurement of the selected dates.

## Feed states

HISTORICAL identifies a stored or uploaded snapshot. SYNTHETIC identifies fictional data and never receives live quotes. During scheduled closure the feed reads MARKET CLOSED. During open sessions a missing, disconnected, future or older-than-15-second heartbeat yields DISCONNECTED. With a healthy heartbeat a tick older than 10 seconds yields DELAYED. A fresh quote is UNVERIFIED until the operator explicitly attests to reconciliation, after which it may show LIVE. Times depend on synchronized clocks. Feed status describes quotes only. It does not guarantee a complete candle stream.

The dashboard polls the monitor every three seconds. Prices are last observations and can be stale. Use Load history to refresh the selected snapshot. During replay the monitor, quality report and full-period summaries are removed. All displayed calculations operate on the revealed prefix. No strategy decisions are produced.

## Native export reconciliation

Before historical clock verification, coverage means observed unique rows divided by inclusive broker wall-clock minutes. The denominator includes non-trading periods and may be affected by clock changes. It cannot measure tradable coverage. All intervals with more than one minute between adjacent bars appear in the local report and archive dashboard.

At initial staging, 15 gaps span 120 minutes each and three Friday-to-Monday gaps span 3,000 minutes each. The other two start on Nov 26 and 27 and span 210 and 3,075 minutes respectively. All 20 were initially unverified. No intraday break appears between successive rows on the same date. Only dated session rules can justify scheduled breaks, weekend closures or holidays. An absent scheduled minute requires investigation before being classified as unexpected data loss. No interpolation occurs. A still-open final row can affect preview values and is excluded from canonical calculations pending confirmation.

## 2026-12-21 diagnostic review

The [local report](data/reports/diagnostic_reconciliation.md) supersedes the staging-only assessment. Four terminal readings matched on XAUUSD specifications and the final closed bar. The export's last minute is partial. The original row remains immutable and canonical OHLCV uses the later completed observation. Earlier rows have a later M1 observation, valid shape, monotone clocks and a consistent instrument. They were not each independently re-downloaded.

The [November 10 MetaQuotes-Demo moderator response, reply 6](https://www.mql5.com/en/forum/516958), [earlier server description](https://www.mql5.com/en/forum/399066/page5), [EU transition dates](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52021XC0427(01)) and observed UTC+02 clocks agree. Europe/Helsinki reproduces the winter offset for the reviewed file. This is an evidence-based mapping for this interval. Neither the moderator statement nor the four snapshots guarantee future broker policy.

The diagnostics return trade windows in seconds. Monday–Friday 0–82800 means 00:00 inclusive to 23:00 exclusive. Saturday 0–0 is ambiguous and Sunday has no returned entry. The working grid excludes weekends based on that profile and the four Friday–Monday intervals. The 1,200 weekday break minutes and 11,520 weekend-pattern minutes are provisional classifications. In-session gaps total 1,365 minutes, including 20 midnight hours and 165 minutes around November 26–27. [Another broker's holiday notice](https://www.tickmill.com/uk/news/thanksgiving-day-in-the-us-trading-schedule-2026) matches the early stops but does not establish the MetaQuotes-Demo exceptions.

Coverage within the first and last observed minutes is 26,737 / 28,102 (95.143%). A whole-date query uses different boundaries. The engine checks whole session buckets even at the edges. It skips M1 gaps and incomplete aggregates, including all D1s, because the first hour is absent. H4 uses server-midnight alignment, including a final scheduled 20:00–23:00 bucket. Counts are independently recomputed from M1. Confirm native H4/D1 boundaries and historical quote sessions with terminal data before treating the grid as broker-exact.

### Stream gate

During configured open hours a missing or disconnected heartbeat or one older than 15 seconds prevents LIVE. Tick age over ten seconds yields DELAYED with a fresh heartbeat. The stream also downgrades LIVE if the latest M1 close is missing or older than 75 seconds. FEED_VERIFIED is an operator attestation for the local profile. The session display follows the configured weekly schedule and cannot establish historical exceptions. D1 publication remains blocked for broker data.

## Session evidence and repeatable stream audit

The worker appends data/monitor/sessions_YYYYMM.jsonl each minute. Compare scheduled_open transitions with heartbeat, terminal_connected, tick, tick_fresh and last_close before and after a boundary. Check for missing sample minutes. A heartbeat with a frozen tick can support an observed quote pause. Require resumption of changing ticks and a new completed M1 in storage before marking reopening observed. Confirm timing against native bars and dated broker notices before editing the calendar. A worker outage or missing heartbeat is inconclusive. Never turn journal observations alone into approved exceptions.

During active trading capture concurrently for at least six minutes in separate terminals from the configured root.

```sh
.venv/bin/python -m scripts.watch_quotes 410
.venv/bin/python -m scripts.watch_db 410
(cd frontend && node observe.mjs)
```

Use the resulting three exact paths with `.venv/bin/python -m scripts.verify_window QUOTES_CSV DB_JSONL BROWSER_JSONL`. The audit joins by heartbeat, checks decimal prices and provisional separation and requires six consecutive closed timestamps in Chrome, the archive and PostgreSQL. Unpaired browser observations are counted separately. Keep captures private.

The panel reports configured active minutes missing in the previous 24 hours ending one minute before the current UTC minute. Midnight uncertainty can therefore contribute missing minutes. Skipped duplicate inputs are cumulative for successful broker imports and distinct from duplicate rows in storage.

Run `.venv/bin/python -m scripts.review_sessions data/monitor/sessions_*.jsonl` to summarize recorded boundaries, interruptions and evidence of the first returning tick and subsequent close. Missing minutes or disconnected samples prevent a continuous observation. A boundary remains a candidate for review. With no recorded boundaries the result is pending.

For native intraday reference files use `.venv/bin/python -m scripts.native_frames PATH_TO_REFERENCE`. The file must retain its reference_FRAME_EPOCH.csv name. The comparison covers overlapping stored periods, with separate counts for OHLCV and current, minimum and last M1 spread. Check that minimum and last differ on a meaningful subset before selecting a convention.

## Technical study gate

One uncovered scheduled minute between eligible bars resets the indicator prefix. No interpolation, cross-gap pivots or pre-close higher frames are allowed. The latest numerical evidence can remain on screen with its timestamp during outages. Current interpretations require a healthy verified stream. See [validation](INDICATOR_VALIDATION.md).

The strict technical gate remains the default. [Phase 3.1](PHASE_3_1.md) specifies the narrow opt-in research exception and the separate classification of incomplete aggregates. A matching recurring gap does not verify a closure.
