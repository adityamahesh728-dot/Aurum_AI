# Reliability record · 23 December 2026

## Forward investigation

At the 48-origin audit the 20 LATE and two MISSED windows all fell completely within sleep intervals paired from local pmset logs, including dark wake as a wake boundary. Zero timing observer polls occurred in those 22 two-minute windows. Every LATE origin had recorded ingestion beyond 120 seconds. The MISSED origins lacked timely feature records. Sleep is the common evidenced availability failure. Poll gaps reached 1077.61 seconds. No evidence establishes the terminal's connectivity during sleep or excludes concurrent causes. CPU contention, time synchronization, power settings and database contention were not independently reconstructed for each gap. Restarts and duplicate workers were not evident in the audit. No correction to the ledger.

|Recorded stage|Samples|Median seconds|P95 seconds|
|---|---:|---:|---:|
|Close to matched export mtime|22|0.616|2.170|
|Matched file to ingestion|22|0.244|0.507|
|Close to ingestion|47|30.464|524.100|
|Feature queue|47|2.968|1033.941|
|Feature calculation|47|0.142|0.230|
|Close to available features|47|31.828|1357.202|
|Available features to persisted issuance|26|2.162|10.872|
|Close to valid issuance|26|5.655|80.318|
|Due to result recording|23|176.429|2025.254|

The 279 recorded observer queries had median 12.19 ms and P95 46.98 ms. No DB errors appeared across 4462 polls. Exact export matches disproportionately cover working periods. Component quantiles cannot be summed. See [clock definitions](SYSTEM_HEALTH.md). A later sample counted 49 opportunities, 27 issued, 162 forecasts, 22 resolved, four pending, one missing. No performance comparison.

## Verification

- sh scripts/run83.sh -m pytest -q passed 637 tests with one existing Starlette deprecation. Synthetic cases include malformed input, database unavailability, locks, backoff, shutdown, interrupted writes, mock restore failure, stale and recovered states and low disk.
- .venv/bin/python -m scripts.test_ledger84 passed with rollback. A real 8819964-byte archive restored into a disposable database at schema 84a001. Production rows were not changed by restoration.
- In frontend run npm run build, npm test and node check-ops.mjs with the canonical service and validated diagnostic available. Build succeeded with a bundle-size advisory. All 15 browser tests passed. Chrome checked 1440 and 390 widths. Duplicate React route keys and a synthetic-view label collision were corrected during verification.
- Repeated and concurrent startup, graceful stop and restart passed. No forced live process crashes, database outages or sleep tests. Failing jobs are simulated separately.
- First 90-second sample had ten successful requests and 86 SSE events. Comparing a new file against an earlier sample start caused false exporter warnings. Fixed the comparison to read current time after stat. A 60-second retest had seven healthy responses, 58 SSE events and no reconnects. Neither test proves sustained uptime.

Run .venv/bin/python -m scripts.soak12 --seconds 900 for 15 minutes. Use 3600, 21600 or 86400 for longer runs. For a detached one-hour sample use the following from the configured project. The Mac can still sleep.

```sh
nohup .venv/bin/python -m scripts.soak12 --seconds 3600 > data/ops12/soak-summary.log 2>&1 &
```

Read the timestamped samples in data/ops12/soak-*.jsonl. Compare RSS by PID and check time gaps, coverage and connection errors. No long-duration run was completed.

## Phase 14 correction

Use [the fixed-slot protocol](ENDURANCE14.md) for all new observations. Earlier sample counts across sleep remain interrupted. The [timestamp audit](FORWARD_RELIABILITY_AUDIT.md) cross-checks actual sleep/wake transitions and separate timing-observer polls. See [the engineering audit](INDEPENDENT_ENGINEERING_AUDIT.md) for the real M1 browser trace.
