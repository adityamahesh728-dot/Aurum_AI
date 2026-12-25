# Phase 4.2 · XAUUSD dataset readiness

> Phase 8.1 update — The Phase 7 status below is historical. [Experimental authorization](TRAINING_ELIGIBILITY.md) now covers six strict M15 tasks. [Prospective collection](FORWARD_TESTING.md) is active for features only. Deployment remains blocked.

22 December 2026 · MetaQuotes-Demo · [Local dashboard](http://127.0.0.1:5173/#readiness)

## Acquisition and verification

The frozen M1 acquisition spans 2025-12-22 07:13 through 2026-12-22 07:12 inclusive in broker time, 12 calendar months across 259 observed dates. Counts below reconcile the same 54 files.

| Category | M1 minutes | Interpretation |
|---|---:|---|
| Acquired | 342,953 | Unique broker minutes after removing 4,300 file overlaps |
| A · Verified | 27,928 | Identical canonical timestamps, OHLC, both volumes, spread and closure |
| B · Research only | 315,025 | Structurally valid, lacking independent confirmation |
| C · Quarantined | 0 | No detected ambiguity, invalid value, source or canonical conflict |
| Protected | 67,049 | Subset of B excluded from research calculations |
| Nonprotected B | 247,976 | Offline exploration with explicit uncertainty only |
| Eligible training | 0 | No approved labels, split and training protocol |
| New promotions | 0 | All independently supported minutes already persisted |

A + B + C equals acquired. The canonical database includes later live observations. Never add its counts to the acquisition. Canonical snapshot through 2026-12-22 10:50 UTC, starting 2026-11-22 23:00 UTC for M1, follows. Strict initialized counts reflect a single live dashboard observation and vary after gaps.

| Frame | Verified closed bars | Initialized studies out of 39 |
|---|---:|---:|
| M1 | 28,266 | 38 |
| M5 | 5,653 | 35 |
| M15 | 1,884 | 26 |
| H1 | 469 | 3 |
| H4 | 105 | 0 |
| D1 | 0 | Restricted |

Recomputed every eligible intraday aggregate from canonical M1 in a repeatable-read snapshot. No missing or extra buckets, closure or value differences. This checks consistency with the configured grid. It cannot establish exact historical broker sessions. D1 still lacks approved boundaries.

## Time policy MQ42.1

Only MetaQuotes-Demo XAUUSD in the fixed acquisition window. [Earlier MetaQuotes server description](https://www.mql5.com/en/forum/399066/page5) identifies Eastern European time with DST. [Moderator response 6](https://www.mql5.com/en/forum/516958) identifies European transitions. The [European Commission schedule](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:52021XC0427(01)) gives March 29 and October 25 at 01:00 UTC in 2026. Four local diagnostic snapshots on December 21 measured +7,200 seconds. No direct summer clock anchor was found.

Use UTC+02 before the March transition, UTC+03 until the October transition and UTC+02 thereafter as candidate offsets. Cross-check Europe/Helsinki folds and explicit boundaries. Reject nonexistent March and ambiguous October 03:00–03:59 local minutes. Neither Sunday contained observations. Mapping alone cannot promote a candle. Preserve wall time, and review any rule change under a new version.

## Session evidence

| Interval category | Intervals | Absent wall minutes |
|---|---:|---:|
| Verified weekend closure | 0 | 0 |
| Verified scheduled closure | 0 | 0 |
| Verified holiday closure | 0 | 0 |
| Observed recurring session boundary | 237 | 160,320 |
| Unexpected missing data | 20 | 279 |
| Unresolved interval | 21 | 22,048 |
| Total | 278 | 182,647 |

Whole gaps receive one classification. Friday–Monday gaps include weekday shoulders with uncertain opening hours. No dated broker evidence certifies the entire interval. The recurring rule requires adjacent weekdays or Friday–Monday, 22:59 or 23:59 last and 00:00 or 01:00 first. Intraday breaks inside 01:00–23:00 range from one to 59 minutes. These flags cannot distinguish no ticks from feed loss. No prices were filled.

The weekday session APIs captured in December returned 00:00–23:00. Actual first/last minutes were 01:00–22:59 on 180 dates, 01:00–23:59 on 42 and 00:00–22:59 on 15. March 27 to 30 moved from midnight to 01:00 openings. October 23 to 26 reversed this before November 2 returned to 01:00. Clock rules alone cannot describe quote availability. Weekdays without observations were December 25, 2025, January 1 and April 3, 2026. November 26 and 27 ended at 21:29 and 21:44. These remain candidates pending a dated MetaQuotes-Demo notice or independent terminal records. See [prior investigation](PHASE_4_1.md). No other broker's calendar was used as proof.

## Audit, lineage and safeguards

Run `.venv/bin/python -m scripts.readiness` for a rollback rehearsal and append `--apply` for the transaction and private report. Requires the original backfill files, captured reference_M1_1797863788.csv, sealed archive, local configuration and PostgreSQL. The command reparses native data, checks SHA-256 checkpoints, compares each staged payload to its source and tests the mapped minute against canonical and captured reference rows. Missing or altered batch files abort publication. Per-row discrepancies are excluded and listed by wall time. Originals stay unchanged. Only independently matched closed reference rows in the reviewed winter period can fill absent canonical minutes. Existing matches remain unchanged. Conflicts during persistence roll back the transaction. The standard writer locks per broker, regenerates complete eligible aggregates and logs new inserts with policy and reference digest. No committed data needed reversal.

The private [report](data/reports/readiness.json) contains all 278 start-inclusive, stop-exclusive gaps, month counts, source hashes and classification totals. GET /api/readiness combines frozen counts with current frame totals. Regenerate after source changes. Monthly heat intensity represents acquired minutes, not percent of expected trading minutes. No acquisition data enters indicator endpoints.

July 1 through September 9 inclusive stays sealed. The staged stream and read-only file both matched the original [SHA-256](PHASE_4_1.md). SQL filters exclude broker-wall holdout rows from offline evaluations and overlapping UTC bars from canonical analytics. The writer rejects protected real M1 inserts. These application controls do not restrict an administrator issuing unrestricted SQL. The original study had already examined later dates. Preserve this sample for the earlier chronological protocol only.

## Development decision

| Work | Decision and limits |
|---|---|
| Chart pattern detection | Proceed with development on verified completed segments, enforcing confirmation delay and reset boundaries |
| Market structure | Proceed on verified intraday frames. Defer session-specific and daily conclusions |
| Feature engineering | Develop causal transformations and availability tests on eligible verified prefixes. Preserve missing values |
| ML training | Blocked. Define causal labels, purge overlapping horizons, document regime coverage and reserve independent tests first |
| Backtesting | Engine and execution-cost tests can proceed. Restrict exploratory replay to complete segments. No annual performance claim |
| Forward testing | Freeze code, configuration, costs and a UTC cutoff before collecting the next unseen closed minute. Record availability times, outages and censored outcomes. Use read-only shadow evaluation with no retuning or orders |

Phase 5 implementation has not begun. No new subscription, external inference or paid feed is required.

## Phase 7 follow-up

The original acquisition and embargo remain unchanged. [ML readiness](ML_READINESS.md) separately measures the later canonical snapshot, technical eligibility, label eligibility and zero approved training rows. Only earlier aggregate counts were used for the protected population.
