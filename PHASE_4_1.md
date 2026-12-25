# Phase 4.1 — Historical validation, 22 December 2026

See [cost audit](COST_AUDIT.md). No paid downloads, execution, training or changes to production market rules.

## Resume the original year on macOS

The single availability file in MT5 Files/Aurum/backfill reports Max bars 100,000, series 100,018 starting 2026-09-07 12:18, terminal first date 2026-01-02 and server first date 2004-06-11. These metadata do not prove M1 coverage. The September 3 batch straddled the loaded boundary. [CopyRates limits](https://www.mql5.com/en/docs/series/copyrates) apply even to small batches beyond Max bars.

1. On MetaQuotes-Demo with Algo Trading off, open **Tools → Options → Charts → Max bars in chart**. Enter **1,000,000** or select that preset. This exceeds 525,600 calendar minutes with room for newer bars. Avoid Unlimited to bound memory. Click OK.
2. Use **File → Exit**, then reopen MT5 through Wine. The [MT5 settings guide](https://www.metatrader5.com/en/terminal/help/startworking/settings) requires a restart. Recheck the limit, demo server, disabled trading and AurumExport23. Expect a temporary feed interruption.
3. Open XAUUSD M1, disable Auto Scroll and use Home repeatedly to load older history. On a Mac keyboard try Fn + Left Arrow. Allow synchronization. Aim for 2025-12-22 06:40 broker time or earlier. The server may supply less.
4. In Navigator → Scripts run **AurumHistory** on XAUUSD M1. Set FromServer to **2025.12.22 06:40:00**, UntilServer to **2026.12.22 06:40:00** exclusive. Keep Samples 120 and PauseMs 750. Fixed bounds preserve original weekly filenames. Do not remove earlier files. Watch Toolbox → Experts. If coverage is unconfirmed, wait for synchronization and rerun with identical bounds. Record remaining limits if progress stops.
5. From the project root run `.venv/bin/python -m scripts.backfill`. The existing importer stages weekly files transactionally, skips known digests and rejects price or volume conflicts. Compare the new availability file and reported count with this baseline. Keep all batches staged until separately verified.

## Evidence and decision

No additional completed files were present beyond the 15 checkpointed batches. Staged coverage is 96,825 broker M1 observations from September 10 01:00 to December 22 06:39 inclusive. PostgreSQL snapshot had 27,918 real M1 bars from November 22 23:00 through December 22 05:02 UTC, 5,583 M5, 1,861 M15, 464 H1, 103 H4 and zero D1. Do not sum staged and verified counts. Comparing the existing winter overlap yielded 27,895 timestamp matches and zero discrepancies across OHLC, both volumes and spread. Zero new promotions. The older 68,930 staged observations lack independent dated session and clock reconciliation.

Four December diagnostics measured UTC+02. A [MetaQuotes forum moderator](https://www.mql5.com/en/forum/516958) describes European transitions. The Europe/Helsinki candidate changes on March 29 and October 25 in 2026. March lies outside the actual sample. October 23 opened at 01:00, October 26–30 at 00:00 or 00:02, November 2 at 01:00. This is consistent with a seasonal schedule shift but does not prove offsets. Both terminal session tables previously indicated weekday 00:00–23:00. Obtain dated MetaQuotes-Demo quotation schedules, clock evidence across transitions and native bar checks before expanding promotion. No other broker's schedule substitutes for this.

Of 75 discontinuities, 53 skipped 120 minutes and 13 skipped 3,000. The October transition weekend skipped 2,940. Four other October gaps skipped 60–62 minutes each. Intraday gaps skipped four minutes on September 24 and one on October 16. November 26 and 27 ended at 21:29 and 21:44 with 210 and 3,195 absent minutes respectively. Holiday attribution remains unverified. These counts describe absent wall minutes including closures, not necessarily lost quotes. No interpolation or D1 relaxation.

## Offline staged research only

Run `.venv/bin/python -m scripts.zone_audit` for the frozen broker-time range above. This standalone read-only experiment never supplies live, strict or application research inputs. It resets at every missing minute, even weekends. Across 76 runs, 19,362 complete M5 bars consumed 96,810 minutes. Fifteen edge minutes were excluded. Ordinal times restart within each run. No UTC mapping is assumed.

Both methods use unchanged Phase 4 defaults, [ten-bar outcomes](ZONE_VALIDATION.md), earliest nonoverlapping interactions per method, and identical input bars. Paired rows require the same selected bar, same role and intersecting bands. ADX at touch describes trend strength below 20, 20 to below 25, or at least 25. Warmup means ADX unavailable. Stability is the percentage of complete windows with no recorded break, expiry, invalidation or role reversal from touch through bar ten. Excursions are mean favorable and adverse moves in ATR across complete windows. Outcome cells show counts and percentages of resolved cases with approximate 95% Wilson intervals. Unresolved equals eligible minus resolved. Intervals ignore serial dependence and do not estimate paired differences.

| Sample and method | Eligible | Complete | Resolved | Rejection | Breakout | Failed break | Stable | MFE | MAE |
|---|---:|---:|---:|---|---|---|---:|---:|---:|
| all dbscan | 865 | 828 | 717 | 321 · 44.8% (41.2–48.4) | 279 · 38.9% (35.4–42.5) | 117 · 16.3% (13.8–19.2) | 57.1% | 1.744 | 1.777 |
| all distance | 870 | 830 | 725 | 313 · 43.2% (39.6–46.8) | 291 · 40.1% (36.6–43.7) | 121 · 16.7% (14.2–19.6) | 56.1% | 1.752 | 1.765 |
| middle dbscan | 175 | 166 | 145 | 67 · 46.2% (38.3–54.3) | 54 · 37.2% (29.8–45.3) | 24 · 16.6% (11.4–23.4) | 59.0% | 1.968 | 1.603 |
| middle distance | 173 | 164 | 142 | 64 · 45.1% (37.1–53.3) | 56 · 39.4% (31.8–47.7) | 22 · 15.5% (10.5–22.3) | 58.5% | 1.933 | 1.587 |
| paired dbscan | 778 | 745 | 651 | 286 · 43.9% (40.2–47.8) | 262 · 40.2% (36.5–44.1) | 103 · 15.8% (13.2–18.8) | 56.0% | 1.672 | 1.774 |
| paired distance | 778 | 745 | 653 | 286 · 43.8% (40.0–47.6) | 264 · 40.4% (36.7–44.2) | 103 · 15.8% (13.2–18.8) | 55.7% | 1.672 | 1.774 |
| strong dbscan | 264 | 255 | 226 | 102 · 45.1% (38.8–51.6) | 86 · 38.1% (32.0–44.5) | 38 · 16.8% (12.5–22.2) | 57.6% | 1.684 | 1.632 |
| strong distance | 270 | 261 | 228 | 101 · 44.3% (38.0–50.8) | 90 · 39.5% (33.4–45.9) | 37 · 16.2% (12.0–21.6) | 57.9% | 1.668 | 1.632 |
| warmup dbscan | 13 | 13 | 13 | 2 · 15.4% (4.3–42.2) | 11 · 84.6% (57.8–95.7) | 0 · 0.0% (0.0–22.8) | 7.7% | 0.966 | 2.952 |
| warmup distance | 13 | 13 | 13 | 2 · 15.4% (4.3–42.2) | 11 · 84.6% (57.8–95.7) | 0 · 0.0% (0.0–22.8) | 7.7% | 0.966 | 2.952 |
| weak dbscan | 413 | 394 | 333 | 150 · 45.0% (39.8–50.4) | 128 · 38.4% (33.4–43.8) | 55 · 16.5% (12.9–20.9) | 57.6% | 1.714 | 1.905 |
| weak distance | 414 | 392 | 342 | 146 · 42.7% (37.6–48.0) | 134 · 39.2% (34.2–44.4) | 62 · 18.1% (14.4–22.6) | 55.6% | 1.758 | 1.888 |

The 778 matched touches produced the same rejection count and only two more resolved breakouts for distance. Matched excursions coincide by construction because entry, role, ATR and future bars are shared. Weak-trend adverse excursions exceeded strong-trend averages under both methods. No method advantage established. This is exploratory evidence without tuning, independent holdout or calibrated probabilities. Hold Phase 5 pending broader verified history and chronological replication.

## Follow-up after capacity increase · 22 December 2026

This supersedes the earlier capacity and coverage baseline. The second availability file (1797916411) reports Max bars 1,000,000 and 531,030 loaded bars from 2025-06-11 01:00. The 2004 server date remains metadata. The actual new export used a 07:13 boundary, 33 minutes later than the earlier run.

All 54 completed files in MQL5/Files/Aurum/backfill were checkpointed. The 347,253 file observations include 4,300 repeats. PostgreSQL holds 342,953 unique broker minutes, up 246,128. A second pass inserted zero across 54 files. The staged range runs from 2025-12-22 07:13 through 2026-12-22 07:12 inclusive, exactly 12 calendar months across 259 observed dates. The verified overlap of 27,928 matched on all seven numeric fields. Zero new promotions from staging.

Verified snapshot through 2026-12-22 05:14 UTC starts 2026-11-22 23:00 UTC for M1. Real closed counts were M1 27,930, M5 5,586, M15 1,862, H1 464, H4 103 and D1 zero. Live ingestion can advance these independently.

### Clock and session evidence

The [MetaQuotes-Demo moderator response](https://www.mql5.com/en/forum/516958) supports European transitions. Local Europe/Helsinki zoneinfo puts the 2026 transitions at 01:00 UTC on March 29 (+02 to +03) and October 25 (+03 to +02). Neither Sunday has staged bars. December diagnostics confirm +02 only for their observation times. No direct summer UTC anchor or dated schedule sufficient to certify the entire archive was found. Candidate conversions stayed outside verified storage.

Of 278 discontinuities, 20 were within a broker date. The 182,647 absent wall minutes include session breaks and weekends. Three weekdays have no bars at all (2025-12-25, 2026-01-01 and 2026-04-03). Treat these and the November early closes as holiday candidates pending dated server evidence. First/last minutes were 01:00–22:59 on 180 dates, 01:00–23:59 on 42 and 00:00–22:59 on 15. March 6 ended 23:59, March 9 ended 23:00, March 27 began at midnight, March 30 at 01:00. October 23 began at 01:00, October 26 at midnight and November 2 at 01:00. A single recurring schedule cannot explain these observations. Obtain broker-specific quotation hours and independent clock samples before promotion. Strict mode, application research mode and D1 restrictions remain unchanged.

### Sealed split and repeated evaluation

Run `.venv/bin/python -m scripts.expanded_audit`. The offline tool uses a read-only database snapshot. It seals 67,049 broker minutes from July 1 through September 9, 2026 in the owner-read-only, Git-ignored data/holdout/july-september-2026.broker.jsonl. SHA-256 is `ae93cadb3153ae24e8481bfa3c55bf88cb747be856c20b443e51dbdda8e0cb9b`. The repeat path checks byte identity and refuses replacement. Storage and timestamp integrity checks only. No zones, indicators or outcomes were computed on this set. The database copy remains staged. Keep this interval excluded in future experiments.

This is a chronological holdout for the earlier study only. September 10 onward had already been used in the original study. For a forward test independent of all previous work reserve new observations after the latest inspected data.

The new evaluation uses only 179,046 broker minutes from 2025-12-22 07:13 until July 1 exclusive. Each gap resets calculations. The 151 runs provided 35,800 complete M5 bars. The unchanged method, ADX groups, excursion units and Wilson intervals are described above.

| Sample and method | Eligible | Complete | Resolved | Rejection | Breakout | Failed break | Stable | MFE | MAE |
|---|---:|---:|---:|---|---|---|---:|---:|---:|
| all dbscan | 1645 | 1582 | 1362 | 636 · 46.7% (44.1–49.4) | 518 · 38.0% (35.5–40.6) | 208 · 15.3% (13.5–17.3) | 59.7% | 1.736 | 1.751 |
| all distance | 1647 | 1582 | 1358 | 643 · 47.3% (44.7–50.0) | 512 · 37.7% (35.2–40.3) | 203 · 14.9% (13.2–16.9) | 59.6% | 1.746 | 1.741 |
| middle dbscan | 336 | 320 | 271 | 126 · 46.5% (40.6–52.4) | 108 · 39.9% (34.2–45.8) | 37 · 13.7% (10.1–18.3) | 58.1% | 1.63 | 1.842 |
| middle distance | 340 | 326 | 275 | 131 · 47.6% (41.8–53.5) | 107 · 38.9% (33.3–44.8) | 37 · 13.5% (9.9–18.0) | 58.3% | 1.64 | 1.82 |
| paired dbscan | 1541 | 1485 | 1279 | 606 · 47.4% (44.7–50.1) | 478 · 37.4% (34.8–40.1) | 195 · 15.2% (13.4–17.3) | 59.8% | 1.744 | 1.739 |
| paired distance | 1541 | 1485 | 1278 | 605 · 47.3% (44.6–50.1) | 478 · 37.4% (34.8–40.1) | 195 · 15.3% (13.4–17.3) | 59.7% | 1.744 | 1.739 |
| strong dbscan | 527 | 514 | 450 | 209 · 46.4% (41.9–51.1) | 164 · 36.4% (32.1–41.0) | 77 · 17.1% (13.9–20.9) | 58.9% | 1.764 | 1.628 |
| strong distance | 526 | 511 | 445 | 204 · 45.8% (41.3–50.5) | 167 · 37.5% (33.2–42.1) | 74 · 16.6% (13.5–20.4) | 57.9% | 1.752 | 1.627 |
| warmup dbscan | 25 | 25 | 22 | 13 · 59.1% (38.7–76.7) | 8 · 36.4% (19.7–57.0) | 1 · 4.5% (0.8–21.8) | 64.0% | 2.473 | 1.622 |
| warmup distance | 25 | 25 | 22 | 13 · 59.1% (38.7–76.7) | 8 · 36.4% (19.7–57.0) | 1 · 4.5% (0.8–21.8) | 64.0% | 2.473 | 1.622 |
| weak dbscan | 757 | 723 | 619 | 288 · 46.5% (42.6–50.5) | 238 · 38.4% (34.7–42.3) | 93 · 15.0% (12.4–18.1) | 60.7% | 1.738 | 1.803 |
| weak distance | 756 | 720 | 616 | 295 · 47.9% (44.0–51.8) | 230 · 37.3% (33.6–41.2) | 91 · 14.8% (12.2–17.8) | 61.3% | 1.763 | 1.79 |

The 1,541 matched interactions had nearly identical resolved rejection frequencies (47.4% and 47.3%). No consistent advantage emerges across strength groups. Keep parameters frozen and leave the holdout sealed. Phase 5 remains pending verified historical coverage and independent testing.
