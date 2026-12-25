# Phase 17.1 · MetaQuotes-Demo XAUUSD · December 25, 2026

## Validated probe

One manifest in the configured MT5_DIR/history17 folder, manifest_1798221283_3124280670.tsv. SHA-256 9a1777bffd951e7b4e0e213b3340ced29fe30c7012a31dc949479da7a841feab. The installed source matches the repository file. Six distinct expected metadata rows, consistent timestamp 17:54:43 GMT, broker, symbol, range, capacity, plausible ordered dates and counts. Metadata error fields are fixed zeros in this exporter. They do not certify synchronization. No saved batches or tick sample row. The active fields are broker wall times with no historical UTC inference.

|Frame|Reported bars|First series open|Current open excluded|
|---|---:|---|---|
|M1|534482|2025-06-11 01:00|2026-12-25 01:00|
|M5|106991|2025-06-11 01:00|2026-12-25 01:00|
|M15|35717|2025-06-11 01:00|2026-12-25 01:00|
|H1|8944|2025-06-11 01:00|2026-12-25 01:00|
|H4|2392|2025-06-11 00:00|2026-12-25 00:00|
|D1|400|2025-06-11 00:00|2026-12-25 00:00|

The configured request 2021-12-25 through 2025-12-22 was not downloaded by this metadata run. The counts describe the entire loaded series. The [server first date](https://www.mql5.com/en/docs/constants/tradingconstants/enum_series_info_integer) of 2004-06-11 is symbol-wide. Terminal history starts 2025-06-11 00:00. The earliest export previously proved by original TSV and checkpoint digest is 2025-12-22 07:13. June availability is provisional until actual CopyRates and validation succeed.

At the previous annual density of 342953 M1 minutes, five years might have 1714765 bars. The one-million limit leaves room above today's reported count but [CopyRates](https://www.mql5.com/en/docs/series/copyrates) can fail outside that limit even in short batches. Increasing the limit cannot guarantee older history. Keep the current setting on the 8 GB machine.

## Exact Mac procedure

Keep algorithmic trading disabled, AurumExport23 running and the demo terminal connected. Use the separate XAUUSD M1 chart. No recompile needed. In Navigator → Scripts drag AurumHistory17 onto that chart. Enter dates in broker time.

1. Test the earliest day first. Set FromServer 2025.06.11 01:00:00 and UntilServer 2025.06.12 00:00:00 exclusive. Choose Frame PERIOD_M1, AvailabilityOnly false, MaxBatches 1, PauseMs 1000, ProbeTicks true. Confirm OK and inspect Experts. A successful file in MQL5/Files/Aurum/history17 confirms only the timestamps actually exported. If unconfirmed, wait for chart synchronization, retry once and retain the manifest.
2. After that test succeeds keep the same start, change UntilServer to 2025.12.22 07:13:00, MaxBatches to 12 and ProbeTicks to false. Keep AvailabilityOnly false. Run three times with identical inputs, waiting for completion each time. The 29 weekly or partial intervals include the first-day test. Existing filenames are skipped. No full-year re-export, restart or setting change required.
3. For older history test a small weekday range in View → Market Watch → right-click → Symbols → Bars, XAUUSD M1, 2025.06.09–2025.06.10, Request. If available, repeat availability only and assess the earlier boundary separately. No change to the extension import range without review.
4. The optional [CopyTicks sample](https://www.mql5.com/en/docs/series/copyticks) asks only for 32 recent ticks. For historical ticks select Symbols → Ticks, XAUUSD, 2025.06.11 12:00 to 12:01, Request. Record the count and timestamps, then check a second short weekday window if empty. Follow the [MT5 history dialog instructions](https://www.metatrader5.com/en/terminal/help/trading/market_watch). Do not request multi-year ticks or protected dates.

## Reconciliation and sizing

Run from ~/Aurum_AI. Preview never writes to the persistent ledger.

    .venv/bin/python -m scripts.acquire171 --limit 32

The validator requires the six metadata frames, matching successful manifest and filename intervals, row counts and valid native records. The entire extension is before the archive. It reports boundary adjacency and pending file ranges. Rehearsal uses disposable SQLite so overlaps are checked across files. Inspect gaps and differing values before explicitly staging with the same command plus --stage. Each batch commits independently. Receipts preserve exact bytes. Staging cannot promote, infer timezones or change eligibility. Earlier history requires separate dated UTC, session and independent close evidence.

A disposable synthetic 10080-row week took 0.385 s, 897210 TSV bytes, 2920448 SQLite bytes including raw receipts, and 52105216 bytes peak Python RSS. At that density a 190000-row extension needs roughly 17 MB of TSV plus 55 MB of SQLite. Budget 250 MB for preview, receipts and temporary writes. Five years at the estimated density would use roughly 650 MB combined before backups, temporary workspace, terminal cache and PostgreSQL. Allow at least 2 GB working space. The one-week MqlRates array is about 0.65 MB assuming 64 bytes per record. Terminal synchronization and Wine overhead are additional and unmeasured. Free disk observed around 32 GiB. Counts are sizing estimates only.
