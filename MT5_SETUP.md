# MetaTrader 5 demo on macOS

The exporter is source code pending compilation and real broker reconciliation. The Python service reads local files. It never needs MT5 login details. No paid API, DLL, WebRequest, trading authorization or Windows Python bridge is required.

## 1. Install the read-only exporter

1. Start the macOS MT5 terminal and sign into a **demo** account inside the terminal. Enable automatic date and time on the Mac. Confirm the exact server name, gold symbol, price precision, historical server timezone rules and XAUUSD trading sessions with the broker.
2. Choose **File → Open Data Folder** in this terminal. If a Wine file manager opens, locate the corresponding folder in Finder under your user Library using Go → Go to Folder. Search the terminal's Wine prefix for MQL5 if necessary. The active terminal's folder is authoritative. Avoid hard-coded prefix paths, which vary by installation.
3. Copy [AurumExport.mq5](mt5/AurumExport.mq5) into MQL5/Experts. Open MetaEditor from MT5, open this source and choose Compile. Resolve any reported errors before continuing. Refresh Expert Advisors in Navigator. Verify the compiled file is in the same terminal.
4. Show the broker's gold instrument in Market Watch and open its M1 chart. Attach one instance of AurumExport. Leave algorithmic trading, DLL access and external network permissions disabled. The EA rejects non-demo accounts, strategy tester runs, symbol mismatches and precision above six digits.
5. Set SymbolSuffix to the exact characters after XAUUSD, including punctuation. For XAUUSD.a use .a. For XAUUSD leave it empty. Prefixes and aliases such as GOLD are unsupported.
6. Set HistoryFrom and HistoryUntil in **broker wall time** on whole-minute boundaries. Start is inclusive, end exclusive. Start zero disables backfill. End zero stops backfill at the current bar open. Set Follow=true to collect newly closed M1 bars. Initially try one completed trading day. Ensure enough history is loaded under Tools → Options → Charts → Max bars in chart. Check Experts and Journal for retries. If a requested range predates available history, move HistoryFrom forward.
7. Locate MQL5/Files/Aurum in the same data folder. Look for quote.csv and bars_*.csv. Drag the folder into Terminal to identify its macOS path, then use the literal path without shell escape backslashes in .env. If macOS denies access, grant the specific app access to the required folder. Keep this folder private and dedicated to one terminal.

## 2. Match the broker profile

Follow DATABASE_SETUP.md, then edit the ignored .env. Set BROKER exactly to ACCOUNT_SERVER, SYMBOL_SUFFIX to the EA value, MT5_DIR to the quoted absolute path of the Aurum folder and FEED_VERIFIED=0. Configure BROKER_TZ and SESSION_JSON from confirmed broker rules.

The following **illustrative example only** uses an IANA zone and a fictional Monday to Friday schedule with an hour break and a holiday. Do not infer your broker's offset from this example or today's clock.

```dotenv
BROKER_TZ=Europe/Helsinki
SESSION_JSON='{"anchor":0,"week":{"0":[[60,1440]],"1":[[60,1440]],"2":[[60,1440]],"3":[[60,1440]],"4":[[60,1380]]},"exceptions":{"2025-12-25":[]}}'
```

- Anchor is the local minute of the D1 and intraday grid origin. Midnight is 0, 17:00 is 1020. Confirm H4 alignment separately. This version uses one common anchor.
- Keys 0 through 6 correspond to Monday through Sunday of the anchor date. Windows are half-open minute offsets from that anchor. Multiple windows allow breaks. Omitted days are closed. Dated exceptions replace that anchor day's windows, including early closes. Split cross-anchor intervals.
- MQL5 exports broker wall timestamps unchanged. Python applies the historical IANA offset for each instant and checks both UTC round trips. Ambiguous fall-back and nonexistent spring-forward wall times reject the batch. No automatic offset guessing occurs. A broker following custom DST dates may have no matching IANA zone. In that case keep ingestion disabled pending a verified offset adapter. The heartbeat uses the computer's UTC clock independently.

## 3. Start and reconcile

Restart FastAPI with the new environment. In another terminal at repository root run

```sh
.venv/bin/python -m backend.app.worker
```

The EA checks every two seconds, publishes a separate quote and exports blocks up to one day. A bar must be older than MT5's current M1 open. The final bar before closure may appear only after reopening. The worker checks every two seconds and processes up to five files per pass, newest first. Completed files move to archive and rejected ones to rejected. Inspect Import progress and /api/imports. Database failures leave files queued for retry. Monitor disk use and back up archives. After downtime re-export an overlapping date range to recover missed minutes. Identical repeats are safe. Conflicts require review.

Before enabling the LIVE label, record the server, symbol, session rules, tested timestamps and discrepancies in a private verification log.

- Compare exported times and all M1 fields with terminal reference bars near session open, close, breaks and both sides of DST transitions. Check UTC against an independent time reference.
- Compare M5, M15, H1, H4 and D1 boundaries, OHLC and volumes with terminal history. Inspect missing minutes and explain differences. A bar with no tick may be absent.
- Compare bid, ask and ask minus bid on several ticks. Stop the exporter during an open session and verify DISCONNECTED after heartbeat expiry. Restart and check recovery, repeated imports and gap repair.
- Only after successful reconciliation set FEED_VERIFIED=1 and restart the API. Reset to 0 whenever the account server, timezone, terminal or configuration changes. This is an operator attestation, not automatic proof.

Implementation references include MetaQuotes [CopyRates](https://www.mql5.com/en/docs/series/copyrates), [FileMove](https://www.mql5.com/en/docs/files/filemove), [OnTimer](https://www.mql5.com/en/docs/event_handlers/ontimer) and [TimeGMT](https://www.mql5.com/en/docs/dateandtime/timegmt).

## Phase 2.2 one-shot diagnostic for MetaQuotes-Demo

The [diagnostic source](mt5/AurumDiagnostic.mq5) was copied to this terminal's MQL5/Scripts directory and compiled with MetaEditor. No EA installation or trading permission is needed for this step.

1. On the Mac, check automatic date and time. In the connected MetaQuotes-Demo terminal, open the exact XAUUSD chart on M1. Allow history to load.
2. In View → Navigator expand Scripts, right-click and Refresh. Double-click AurumDiagnostic or drag it onto the chart once. Leave trading, DLLs and external requests disabled.
3. Check the Experts tab for the saved filename. Choose File → Open Data Folder → MQL5 → Files → Aurum. Find diagnostic_<number>.tsv. In Finder use Shift-Command-G with the following directory if Wine opens its own file browser.

```text
~/Library/Application Support/net.metaquotes.wine.metatrader5/drive_c/Program Files/MetaTrader 5/MQL5/Files/Aurum/
```

4. Review the diagnostic. It records server name, estimated server time and last quote, computer GMT, observed difference in seconds, symbol and price format, current quote, weekly session offsets in seconds, previous M1 and the exported tail if available. No account ID, balance, password or order data is requested. A missing session entry is inconclusive.
5. Check the Dec 21, 2026 09:21 broker minute against the original OHLC, both volumes and spread after a newer bar exists. If export_tail_unconfirmed appears, load that chart interval or re-export it to a new file. Keep the original.
6. Obtain dated broker documentation or independently UTC-anchored observations confirming the historical timezone and DST policy for Nov 23 through Dec 21, 2026. Confirm weekly hours, any dated exceptions (especially Nov 26–27) and chart alignment before promoting. A current offset alone cannot establish those facts.

MetaQuotes describes [TimeTradeServer](https://www.mql5.com/en/docs/dateandtime/timetradeserver) as a client-side estimate. [TimeGMT](https://www.mql5.com/en/docs/dateandtime/timegmt) uses the computer clock. [SymbolInfoSessionTrade](https://www.mql5.com/en/docs/marketinformation/symbolinfosessiontrade) supplies weekday sessions. The diagnostic does not infer a historical calendar from them.

## Continuous stream on this Mac

AurumExport23 (mt5/AurumExport.mq5) is attached. Use one EA writer on XAUUSD M1. The older AurumReference also wrote forming.csv for 30 minutes, so avoid rerunning it. AurumReference24 (mt5/AurumReference.mq5) exports only completed native M1, M5, M15, H1, H4 and D1 files. Refresh Navigator → Scripts and run it once if additional comparisons are needed. Keep the EA attached. Keep ExpectedServer=MetaQuotes-Demo, SymbolSuffix empty, Follow=true and both history bounds zero. Leave algorithmic trading, DLLs and WebRequest disabled. Check Experts for errors and verify the provisional panel says MT5 M1 as the minute changes. Sampled bids are a fallback and can miss extremes.

Run ./start.sh in the configured repository. It checks PostgreSQL, applies migrations and starts missing services. Ctrl+C stops its own children and preserves the volume. The worker locks the export directory. Watch JSON events for heartbeat lag, import counts and failures. Check /api/feed for queue depth and freshness. The terminal-global checkpoint tracks publication by server and pair. Keep queued files until processed. Restarting the worker drains the queue. If published files were lost, request an explicit overlapping HistoryFrom in broker time and check conflicts against native rates.

This installation passed the quote and closed M1 checks in PROGRESS.md. Keep FEED_VERIFIED=0 on new or changed profiles until independently reconciled. Repeat the comparison after the EA change. Use scripts/watch_quotes.py and frontend/observe.mjs with Chrome to record another window. The scripts.audit_stream module targets the specific December 21 private capture and archive, so select new input filenames before auditing a different window.

## Optional native study snapshot

AurumStudies.mq5 is a separate read-only script. Use it on the connected XAUUSD M1 demo chart with the EA left attached and all trading permissions off. See [snapshot comparison](INDICATOR_VALIDATION.md). The two AurumReference24 batches already reconciled M5, M15 and H1 spreads.

AurumHistory.mq5 provides the extended [Phase 3.1 capture](PHASE_3_1.md). Refresh Scripts and run it on XAUUSD M1. No trading, DLL or external network permissions are required. The original AurumStudies script still captures a single completed minute.
