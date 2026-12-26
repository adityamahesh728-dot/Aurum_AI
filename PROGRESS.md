# Development progress

## 2026-12-21 · Phase 1

Started from an empty directory. Initialized Git on main, a Python 3.12 virtual environment, FastAPI and a React TypeScript project. Added locked dependencies, documentation, strict CSV preview, labelled offline generator and export script, chart and dashboard.

| Check | Result |
|---|---|
| Python pytest | 15 passed, including MT5-style headers, invalid data, size limit, snapshot isolation and exact 288-bar synthetic round trip |
| TypeScript and Vite production build | Passed |
| Playwright with local Chrome, FastAPI and Vite | 1 passed. Canvas visible, zoom and fit controls clicked, import accepted, bad upload retained prior snapshot, demo restored, no page overflow at 390 px |

Starlette emitted a deprecation warning about its HTTPX TestClient integration. Review on the next dependency refresh. Browser automation checks interactions and layout width, without pixel comparisons.

No broker file or account was supplied. Real-world MT5 reconciliation, gap detection, live connectivity, persistence and multi-timeframe validation remain open for Phase 2. No signals, models, backtests or trading operations were run.

## 2026-12-21 · Phase 2 software implemented, broker gate open

Added PostgreSQL storage, SQLAlchemy Core, an Alembic migration, Compose configuration, a demo-only MQL5 exporter and a polling worker. Added session-aware M1 aggregation through D1, quality and feed reporting, historical APIs and replay. Kept the Phase 1 preview independent. Added separate synthetic fixtures and a dashboard source selector.

| Verification | Outcome |
|---|---|
| Python suite with temporary SQLite | 31 passed including the original 15 tests |
| Same suite with private PostgreSQL | 31 passed. Includes transaction rollback, repeat imports, restart handling, DST, gaps, all frames, delayed and disconnected states and replay cutoffs |
| Alembic upgrade and comparison | Applied on PostgreSQL. No pending schema changes |
| PostgreSQL process restart | All 288 seeded synthetic M1 rows remained available |
| Chrome against FastAPI, Vite and PostgreSQL | 3 passed. Original preview, replay prefix and controls, fixture M5 history and quality panel |
| Frontend production build, pip check and git diff --check | Passed |
| Docker Compose | YAML parsed. Docker unavailable so container startup remains untested |
| MT5 | Static checks only. No MetaEditor compilation, broker data, terminal connection or live verification |

The existing Starlette TestClient deprecation warning remains. Test servers were stopped. The temporary PostgreSQL runtime and test cluster are outside the repository in the system temporary directory. No personal .env was created. No paid API, execution or model training was introduced.

Next gate is broker reconciliation using MT5_SETUP.md. Confirm historical UTC and DST mapping, D1 and H4 anchors, exact candle and volume comparisons, terminal quote timing, disconnect and recovery. Historical replay simulates market close time. Versioned as-received replay remains future work.

## 2026-12-21 · Phase 2.2 broker-time archive

- Verified Docker Engine 29.10.2 and Compose 5.8.1. Created owner-only ignored .env. Started PostgreSQL 16 on 127.0.0.1:5432 with its named volume. Applied Alembic through 88ff846c6633. No schema drift.
- Validated 26,737 MetaQuotes-Demo XAUUSD M1 records. Staged all, restarted the container, then repeated the load. All 26,737 were identical and no additional records were inserted. Canonical imports remain zero. Original and project copy preserved.
- Audited 20 unverified intervals covering 14,085 absent wall minutes. Trading-session coverage, broker DST and final candle closure remain open. Report in data/reports/native_reconciliation.md.
- Installed and compiled AurumDiagnostic in Wine MetaEditor with zero errors and warnings. It has not been run on a chart. Follow MT5_SETUP.md before attempting promotion.
- Regression results: 43 Python tests passed on SQLite and the same 43 on isolated PostgreSQL. Three Chrome workflows and the frontend build passed. Separate Chrome check against the Compose archive verified source label, counts, prices, chart, 20 gap rows and 390 px page width. Existing Starlette deprecation warning remains.
- No live verification, ML, trading or Phase 3 work performed.

## 2026-12-21 · Phase 2.2 diagnostic reconciliation

Read and validated four MetaQuotes-Demo XAUUSD diagnostics from Wine. All showed UTC+02 and agreed on the completed 09:21 bar. The winter clock mapping uses independent references documented in DATA_QUALITY.md. Replaced the partial tail only in canonical storage and reconciled display. Original file and native OHLCV remain unchanged.

PostgreSQL received 26,737 M1 timestamps including one corrected candle. A second pass added zero. Verified the entire result independently with pandas, including timestamps, OHLC, both volumes, spread and closing times. M5 5,347, M15 1,782, H1 444, H4 99, D1 0. The first audit mistakenly allowed the first H4 bucket to start at 01:00. Checking from midnight corrected the audit and all counts matched without changing stored data. Local evidence and per-gap report are in data/diagnostics and data/reports/diagnostic_reconciliation.md.

Remaining evidence includes historical quote hours for 00:00–01:00, dated November 26–27 exceptions, the Saturday zero-length entry and direct MT5 H4/D1 boundary comparisons. The weekly model yields 95.143% provisional coverage. Do not treat 1,365 unresolved minutes as confirmed feed loss.

Regression results include 47 tests on SQLite and the same 47 on isolated PostgreSQL, three Playwright workflows, Alembic check, TypeScript build and Chrome verification of the actual archive, gap table, mobile layout and H4 display. Existing Starlette and pandas/NumPy deprecation warnings remain. Exporter installed and compiled with zero errors and warnings. No EA attachment, worker startup, automated trading or machine learning. Local FastAPI and Vite servers restarted.

## Phase 2.3 · 21 December 2026

- MetaQuotes-Demo XAUUSD, UTC+02 observed. PostgreSQL migration, continuous worker, JSON events, SSE dashboard and ./start.sh exercised locally. Recovered 390 M1 records from native rates. Repeating the import added zero. At 14:10 UTC all 27,145 stored M1 timestamps were unique.
- Local data/monitor/audit.json captured 326 valid quotes, 312 bid changes, 17 exporter bars matching storage, nine also matching an independent native read. All 27,136 native M1 rows matched. Chrome showed six consecutive closed bars starting 14:02 through 14:07 UTC. All 144 paired browser quotes matched. Two empty or connecting samples were excluded. Median sampled tick-to-display age was 2.082 s, maximum 4.203 s. A worker outage triggered DISCONNECTED and one queued candle recovered 53.734 s after close. Terminal network loss was not induced.
- Both terminal session APIs reported weekdays 00:00–23:00 broker time, Saturday 0–0 ambiguous, no Sunday entry. Native M1 began at 01:00 despite midnight H4 and D1 labels. Last observed minutes on November 26 and 27 were 21:29 and 21:44. Historical exception schedules remain unconfirmed.
- Comparing available M1 to completed native bars matched OHLC and volumes on 124/124 H4 and 20/20 D1. All 101 stored overlapping H4 matched. Withheld 23 H4 and all D1 under completeness rules. Native spreads matched the minimum on all reference bars and the last on 87 H4 and zero D1. No prices filled or calendar changes made.
- 52 backend tests and four Playwright cases passed. Production build passed. Chrome confirmed LIVE after reconciliation, changing ticks, database connection, five enabled timeframe selections and D1 lock. The separately compiled AurumExport23 still needs an on-chart handover and verification. See MT5_SETUP.md.

## Phase 2.4 · 21 December 2026

- Terminal log confirmed removal of AurumExport and attachment of AurumExport23. The active source matched the repository. File events initially showed two writers. The updated reference collector AurumReference24 no longer publishes forming bars and compiled with zero errors and warnings.
- The independent window captured 173 paired database quotes, 143 browser matches and all six consecutive M1 timestamps from 14:17 through 14:22 UTC. Median close-to-insert time was 2.49 seconds and maximum 4.39 seconds for those six. Browser samples included 136 native provisional bars and seven unavailable bars, two during DELAYED. No provisional prices entered history.
- During a 42-second worker pause the feed moved from LIVE to DELAYED and DISCONNECTED. The queued M1 closed at 14:24 UTC was inserted at 14:24:07.094 UTC and LIVE recovered. Full and repeat startup succeeded. The reliability panel reports real stored counts separately from skipped import duplicates.
- All 21 broker dates started at 01:00. Eighteen completed days ended at 22:59, November 26 at 21:29 and November 27 at 21:44. No gaps occurred inside these daily runs. Both weekly session reports agree on 00:00–23:00. No dated exception evidence was found. Keep the calendar unchanged.
- Revision 24a001 switched real MetaQuotes-Demo H4 to the minimum M1 spread. Native comparison matched 101/101 eligible OHLCV and spread values. Last spread would match only 72. The 23 withheld H4 periods and D1 remain excluded. No M1 prices changed.
- 56 backend tests on SQLite and isolated PostgreSQL, five Chrome tests and the frontend production build passed. A FastAPI test client dependency deprecation warning remains. Review sessions with scripts.review_sessions. Actual closure, reopening, weekend, terminal network recovery and seasonal offset observations remain pending.
- Conditional readiness for Phase 3 descriptive analytics on complete closed M1, M5, M15, H1 and eligible H4 windows. Avoid any unresolved boundaries. No order or model capability added.
- At 20:01:28 IST MT5 removed the original reference script. The follow-up observation recorded 22 EA-specific temporary-file events and zero reference temporary-file events. There were 23 distinct native provisional OHLC samples and 23 PostgreSQL heartbeats matching observed provisional prices. At 14:33 UTC the database reported 27,168 M1 rows and zero stored duplicates. Native M5, M15 and H1 spread evidence is still pending.

## Phase 3 · Technical Intelligence · 21 December 2026

- Added closed-bar studies, direction and independent trend strength, regimes, confirmed events and divergences, retracement levels, historical cutoffs, multi-frame explanations and a responsive chart with linked panes. See TECHNICAL_ANALYSIS.md.
- Both AurumReference24 batches supported minimum M1 spread on all eligible intraday bars. Applied revision 30a001 and rechecked all overlapping rows. Historical review passed. No real M1 prices changed.
- 76 backend tests passed on SQLite and isolated PostgreSQL, six Chrome tests passed and the production build succeeded. Live Chrome verified the M1 transition and historical cutoff. See INDICATOR_VALIDATION.md for numerical evidence and limitations.
- The session journal remains active. D1, VWAP, dated holiday evidence, midnight rules, real reopening and network outage certification remain pending. No Phase 4, paid services, trading or learning features added.

## Phase 3.1 · 22 December 2026

- Added strict and research continuity, selectable EMA9 and SMA9 signals, per-study availability and a private native validation report. Chrome confirmed real M15 mode isolation and the mobile layout at a shared historical cutoff.
- At 04:35 UTC the strict M1/M5/M15/H1/H4 windows contained 335/67/22/5/5 bars. Research had 21,455/4,291/1,430/357/80. H4 was overdue. EMA200 remained withheld below 200 bars. PostgreSQL held 27,890 completed M1 records.
- AurumHistory compiled without errors or warnings. Isolated staging migration applied. The initial AurumStudies output had one candle. Multi-candle native validation and the terminal's one-year coverage require the extended capture. No calendar or trading permissions changed.
- 80 tests passed on SQLite and isolated PostgreSQL, seven Chrome regression cases passed and the production build passed. See PHASE_3_1.md.

## Phase 4 · 22 December 2026

- Preserved d71058b. Staged 96,825 distinct M1 records across 15 files with zero repeat insertions. All 27,895 overlaps matched. Coverage begins September 10, short of the requested year. No promotion. Both indicator captures yielded 120 unique matched observations.
- Delivered strict and research zone views, causal pivots, DBSCAN and baseline clustering, state transitions, confluence, six-factor scores, conditional reference levels, archived snapshots, historical evaluation and a replay dashboard. See ZONE_VALIDATION.md for the locked outcome rules and descriptive results.
- 92 backend tests passed on SQLite and isolated PostgreSQL. Eight Playwright tests and the production build passed. Real Chrome verified 390 px width, chart selection, inspection, replay and mode changes. The existing FastAPI test-client deprecation warning remains.
- D1, session-specific reference levels without dated evidence and unverified backfill remain excluded. No model training, trading or Phase 5 development.

## 2026-12-22 — Local cost audit

Reviewed application sources, installed packages, configuration and running sockets. No automatic paid integration identified. See [cost audit](COST_AUDIT.md) for external traffic, assumptions and limits. Added the standing cost policy to AGENTS.md. Documentation only.

## Phase 4.1 — 22 December 2026

[Cost recheck](COST_AUDIT.md) and [historical validation](PHASE_4_1.md) completed on available data. Staging remains isolated. Pending MT5 limit increase, year export, dated session confirmation and out-of-sample replication. No Phase 5 work. Backend 94 passed with one Starlette deprecation warning, frontend build succeeded and eight Chrome tests passed. Phase 4 checkpoint a89a8fb preserved.

## Phase 4.1 expansion · 22 December 2026

[Expanded history and sealed evaluation](PHASE_4_1.md) supersede the previous capacity limit. All 54 files processed twice, 342,953 unique staged M1 bars and zero repeat inserts. No promotion. Isolated 67,049 holdout records. Repeated M5 comparison on 35,800 complete bars. Backend 95 passed with one deprecation warning, frontend built and all eight browser tests passed. Await historical clock and session evidence before Phase 5.

## Phase 4.2 · 22 December 2026

[Dataset readiness](DATASET_READINESS.md) reconciles 342,953 minutes and 278 gaps. PostgreSQL rollback rehearsal and applied audit agreed, with zero new eligible inserts. Confirmed both holdout digests. Verified all eligible aggregates against M1. Fixed a query guard name collision caught by regression tests. Final backend 99 passed with one Starlette warning. Frontend build and nine Chrome tests passed. The live readiness page fit a 390 px viewport and showed strict availability. Phase 5 and ML remain unstarted.

## Phase 5 · 22 December 2026

Started from 8a24966. Implemented 43 deterministic detector names, lifecycle, quality decomposition, historical zone context, bounded five-frame scanner, cutoff replay, explicit immutable archives and a feature schema without labels. Strict remains default. No holdout observations used. [Validation](PATTERN_VALIDATION.md) reports 27 names observed in sampled windows and 16 awaiting examples. Strict M15 had four complete ten-bar windows across types at the recorded cutoff.

Fixed stale-frame timing, excluded already-breached candidates and restored selected chart focus after mobile resize. Final regression run passed 250 backend tests (one Starlette deprecation warning), production build and 10 Chrome tests. Inspected the local desktop and 390 px captures. Screenshots stay outside Git. No Phase 6, ML training, paid integration or trading.

## 2026-12-22 — Phase 6

Preserved f934133. Added structure S6.1, evidence inspection, temporal evaluation, versioned feature snapshots and bounded pattern retrieval. [Validation](STRUCTURE_VALIDATION.md) records the Phase 5 audit, measured payloads and strict sample limitations. Backend 273 passed, browser 11 passed, production build passed. Checked desktop and mobile in Chrome. No holdout evaluation, trading, training or paid service added.

## 2026-12-22 — Phase 6.5

Preserved 449bf00. Market Intelligence is the default route and #preview retains the CSV demo. [Snapshot validation](MARKET_SNAPSHOT.md) matched 2,133 events, pattern results and both structural layers on 710 strict M1 observations against fresh replay. A regression test caught repeated events during incremental extension. Preserving the prior prefix length corrected it. The 279 backend and 13 Chrome tests passed, including the earlier 284 checks. The old root preview workflows now open #preview. Vite production build passed. One existing Starlette TestClient deprecation warning remains.

[Dashboard measurements and screenshots](UNIFIED_DASHBOARD.md) include the observed 16:06 UTC automatic M1 close and a strict historical replay. Research history can cost more time and memory. News and predictions remain unavailable. No external integration, execution, training, protected sample evaluation or Phase 7 work.

## 2026-12-22 • Phase 7

Preserved 720d4ca. Local strict publication through 16:16 UTC produced 36,796 vectors and 673,419 separate label rows. Q7.1 admits 35,458 feature rows and 35,370 resolved direction-1 pairs across frames. M15 has 1,576 such pairs. Training remains blocked. [Audit](DATA_LEAKAGE_AUDIT.md) documents trial corrections and exact prefix equality after an actual one-minute extension. Checked both Parquet row counts and column separation. Backend 304 passed with the existing TestClient warning, Chrome 14 passed and production build passed. The lab was inspected with the local PostgreSQL-derived publication and on a 390 px viewport. No holdout prices, inference, model fitting, paid integration or trading.

## 2026-12-23 — Phase 8.1 experimental research

Preserved e6ccae2 and the Phase 7 publication. Six M15 tasks, 97 distinct fold fits by configuration and 37 matched control panels. Identical registry digest on repeat. See [experiment record](ML_EXPERIMENTS.md). Probability performance and calibration failed to justify promotion. No protected access, shadow predictions, deployment or execution.

316 Python tests passed including twelve new cases, with one Starlette TestClient deprecation warning. All 14 Playwright regressions, production build and local Chrome registry check passed, including mode isolation and 390px layout. At 03:00 UTC 16 prospective snapshots included four eligible, nine late and three warm-up. Two gaps censored three origins. One pending, zero resolved. Keep the machine awake and investigate latency before any prospective evaluation.

## 2026-12-23 — Phase 8.2

Preserved 62353f8. Six CPU classifiers, five targets, 30 panels, 198 outer tree fits including 18 group probes and 120 inner pilots in the published run. See [results](MODEL_COMPARISON.md) and [budget](HYPERPARAMETERS.md). An initial float32 serialization failure required an identical rerun. No configuration changes. The successful comparison measured 49.76 s and 259.22 MiB peak process RSS. All 198 referenced artifact hashes passed. No compact algorithm consistently beat frequency. The small exploratory Extra E difference was inconclusive.

At 03:15 UTC feature collection was caught up with five eligible records in 17 snapshots. Sleep and late batches remain risks. [Timing report](PROSPECTIVE_RELIABILITY.md) documents what was measurable. No archive promotions, no changes to the training snapshot, no protected access, predictions or deployment. Test evidence includes 336 Python passes with one Starlette deprecation warning, 14 Playwright passes, a successful production build, and a separate Chrome smoke check including direct comparisons, 390px width and research-mode isolation.

## 2026-12-23 — Phase 8.3

Preserved 7251dc7. Strict four-bar M15 expanding evaluation only. Verified 5,040 historical explanations and completed 24 chronological refits with two calibrators per fit. No validated predictive advantage. No live forecasts, deployment, paid integration, trading, protected access or changes to original classifications. See [report](EXPLAINABLE_AI.md) and [observation evidence](PROSPECTIVE_RELIABILITY.md).

352 Python checks and 14 Playwright regressions passed plus a separate Chrome smoke test of historical retrieval, model selection, class-specific calibration, drift, coverage, mode isolation and 390px layout. Vite build passed. One existing Starlette deprecation warning. The optional caffeinate script passed shell syntax checks and remains off pending explicit use. The original collector continues independently.

## 2026-12-23 — Phase 8.4

Preserved eef9820. Activated S8.4.1 at 04:22:35.684877 UTC. One explicit fit from 1,249 earlier development rows produced the frozen panel of six predictors. No prospective or protected training inputs. At the 04:30 UTC close, all six real forecasts were recorded at 04:30:05.727965. Six checked explanations followed asynchronously. The first origin is pending until at least 05:30 UTC. As of 04:34 UTC there are zero resolved origins, no performance claims and no automatic promotion.

R84.1 diagnostic coverage reached 1,104/1,573 versus 219/1,573 originally, with higher switching frequency. The old classifiers and model inputs are unchanged. See [observation report](OBSERVATION_SESSION.md) for health and commands.

372 Python checks and 14 Playwright regressions passed, including the earlier 366 checks. Production frontend build passed. Additional checks covered an isolated rolled-back PostgreSQL schema, live pending-panel Chrome inspection, 390px layout, rejection of premature detail requests, duplicate worker lock and foreground caffeinate shutdown. One existing Starlette warning. Recovery logic was exercised with isolated fixtures. Live Docker, terminal, network outages and a full real outcome cycle remain unverified. No permanent services, paid integration, remote push or trade execution.

## 2026-12-23 · Phase 9

Built [S9.1](STRATEGY_ENGINE.md) from adc85aa with all 15 definitions, signed evidence, scenario arithmetic, explicit research capture, a dashboard and unified context link. [Validation](STRATEGY_VALIDATION.md) covers 91 strict M5 closes, 11 matching observations and 10 first confirmations. Passed 425 Python and 14 browser tests, production frontend build, separate desktop/mobile checks and rolled-back PostgreSQL ledger checks.

At 04:50 UTC S8.4.1 still matched its activation digest. Two opportunities had 12 forecasts, both pending and zero resolved. The first target ends at 05:30 UTC. Collector uptime was about 11 h 40 min with 23/39 earlier-stream captures, 16 missed. No outcomes were reconstructed. Session verification, longer chronological coverage and future independent validation remain pending. No Phase 10 work or trading.

## 2026-12-23 · Phase 10

Preserved 8eb8273 and froze BT10.1 at d74eb0a. [Study results](BACKTEST_VALIDATION.md) cover 1,921 M15, 5,763 M5 and 28,815 M1 decision bars with 22 strict segments per frame. A reference net results were −19.75R, −27.44R and −192.11R respectively. The only positive frame-level reference combination, M5 E, reversed under adverse costs. No production conclusion.

Passed 452 Python tests and 14 browser regressions, frontend build, independent Chrome desktop/mobile checks, prefix comparisons, job completion, cancellation and ledger integrity checks. At 05:07 UTC S8.4.1 remained online with the original digest and 18 predictions across three pending opportunities. No protected records, model fitting, order execution or Phase 11 work. Verified broker costs, historical executable quotes and session approvals remain unavailable.

## 2026-12-23 · Phase 10.1

Preserved 63c4371, d74eb0a and S8.4.1. Committed the [predefined design](ROBUSTNESS_PROTOCOL.json) at 4aa1d15 before the study. Completed 113 of 144 permitted runs. [Robustness results](STRATEGY_ROBUSTNESS.md) separate modeled costs, elapsed horizons, directional objectives, exit stability, single filters and one-position portfolios. No original A strategy met the candidate criteria. No parameter selection, model training, trading, external API, protected sample or Phase 11 work.

Independent reconciliation covered 3,275 signals and 2,943 settlements. 478 Python tests and 14 browser regressions passed, alongside the build, desktop/mobile checks, JSON and CSV checks and the isolated PostgreSQL ledger check. The MQL5 cost diagnostic has not been run. Historical executable prices, actual commission and swap terms remain unknown.

At 05:30:21 UTC on 23 December 2026 the first S8.4.1 opportunity was resolved. Five issued opportunities, 30 individual forecasts, four pending, zero missed shadow opportunities. The broader collector had captured 26 of 42 expected observations over 12 h 20 min with 16 missed. Shadow median issuance latency was 5.73 s, maximum 6.77 s. The 50-origin descriptive review threshold has not been reached.

## Phase 11 · 23 December 2026

Added the read-only assistant, replay ingestion filter, bounded context, browser chart and optional explanation ordering. [Validation](ASSISTANT_VALIDATION.md) records 613 backend and 14 existing browser passes, separate Chrome checks and a successful production build. S8.4.1 stayed unchanged. Current broker cost diagnostic and actual local language model execution remain unverified.

## Phase 12 · 23 December 2026

Validated the current MT5 cost snapshot, unified local navigation on port 8120, retired four verified independent preview pairs and preserved the legacy ingestion group. Added supervision, monitoring, local notifications and timestamped backup with disposable restore. [Reliability testing](RELIABILITY_TESTING.md) records 637 backend tests and 15 browser tests, sleep correlations, startup rehearsals and two short soaks. See [performance](PERFORMANCE_REPORT.md) and [security](SECURITY_AUDIT.md). The S8.4.1 digest remained cce9a31e4363199ecd2581da49f6973c5071c8677a5e0105395eda4c72d76c48. No new predictions were constructed retroactively.

## 24 December 2026 · Phase 13

Implemented the [trader workspace](TRADER_WORKSPACE.md) from checkpoint 02e3aba. Backend 649 passed with one Starlette deprecation warning. Browser 18 passed. PostgreSQL ledger rollback check and production build passed. Chrome captured six widths in both themes. [Verification](USABILITY_TESTING.md) records five offline samples caused by a restart during sampling. Continuous endurance and human comprehension remain open.

At the final service check S8.4.1 issuer and review were online. 42 of 106 opportunities issued (39.62%), 38 resolved, three pending and one missing. Exclusions included 48 late, 14 missed and two clock cases. Collector captured 122 of 143. Protocol digest unchanged. No prospective comparison released.

## 24 December 2026 · Phase 14 independent audit

Reviewed 12ac382 and added the local Validation Centre, printable consent protocol, anonymous pilot tools, deterministic reference fixtures and private reconciliation probes. See [engineering findings](INDEPENDENT_ENGINEERING_AUDIT.md). The 57 additional forward origins yielded 15 issuances. Actual full-window sleep covered 38 unissued records including two CLOCK rejections. The first 50-resolved review was produced by the unchanged service. No prediction release or promotion.

663 backend checks and 20 browser checks passed. One new strict expected failure documents the price-origin-sensitive spinning top. The existing Starlette warning remains. The first concurrent browser pass timed out in two startup tests. The isolated full rerun passed after placing the lazy view declaration below imports. The PostgreSQL rollback check, production build, private Chrome profiles at 390 and 1440, three replay comparisons, 386 stored candle checks, 38 technical outputs in each signal mode and frozen protocol digest were checked. See ENDURANCE14.md for distinct continuity runs. No human responses recorded.

Smoke test passed 90/90. The one-hour observation exceeded the SSE gap and reconnect limits by slot 260. See [the timed record](ENDURANCE14.md). The remaining slots were left running at checkpoint. At 12:47 UTC both forward services were online with 58/122 issued, 53 resolved, four pending and one missing. No model promotion.

## Dashboard navigation hotfix · 24 December 2026

Reproduced a cross-site Chrome document request returning HTTP 403 and an empty JSON object before static routing. Direct navigation returned 200 HTML. Permit top-level GET / document navigation while keeping cross-site API, iframe and write requests blocked. Check React root, module, stylesheet, HTTP content types and direct plus external-link navigation in status. The doctor and web readiness endpoint now reject missing entry assets. Isolated Chrome verified port 8121 with a cross-site link, live chart and reload during sampling. The browser journal remains origin-local.

The full backend rerun passed 666 checks with one pre-existing expected failure and one deprecation warning. The hour sampler was left active and its artifacts unchanged. Its component-name PID mapping flagged extra web processes during preview and isolated TestClient checks. Slots 325, 334, 336, 342 and 344 still contained canonical PID 15167 alongside another PID. These flags cannot establish an actual 8120 restart. The earlier independent SSE failures remain valid.

## Phase 15 · 24 December 2026

Preserved 8787bd8 and S8.4.1 cce9a31e4363199ecd2581da49f6973c5071c8677a5e0105395eda4c72d76c48. The first 50-origin comparison is descriptive. Extra-E led log loss, no promotion. Added separate exact-grid candle classification, local intent handling, shared provenance, participant filtering, observation controls and SSE recovery. See PHASE15_DEFECT_REGISTER.md. The sealed evaluation missed its objective at 223/300. Production build, guarded web restart, PostgreSQL ledger integration, consistency replay, 694 backend passes with one frozen xfail and one deprecation warning, 21 Chrome passes. Legacy session fallback rechecked with 28 targeted passes and production Chrome. See ENDURANCE15.md for timed measurements.

Timed results 90/90 healthy then 353/360 healthy. One-hour continuity failed with two reconnects, five unhealthy payloads and 9.416 s maximum gap. No missing slots. Lifetime ledger at 18:10 UTC showed 65/143 (45.45%), 48 late, 28 missed and two clock exclusions. All five new origins since the 60/138 browser check were issued. This short interval cannot establish sustained improvement.

## Phase 16 · 25 December 2026

Verified Chrome desktop and mobile, 701 backend and 22 browser passes, one frozen expected failure. Paired assistant exact results 42/58 to 48/58. Both fresh timed runs failed the LIVE requirement with stale quotes despite no reconnects. Preserved interrupted run and all historical failures. See PHASE16_ENGINEERING_REPORT.md and PROJECT_READINESS.md. No new paid service, financial training, holdout use or trading.

## Phase 17 · 25 December 2026

Reconciled nonprotected archive segments, compared native frames, audited all nine missing outcomes and measured strict label sufficiency. No new eligible promotion. H17 acquisition awaits manual terminal compilation. Active-market endurance remains pending. See PHASE17_RESULTS.md for reproducible results. No Phase 18 work.

## Phase 17.1 · 25 December 2026

Validated the six-frame terminal manifest. 534,482 M1 bars reported, no tick row or new candle files. Prepared a manifest-checked pre-archive extension preview and bounded importer. See PHASE17_1_ACQUISITION.md. No historical promotion or model changes.

## Phase 18 · December 25, 2026

[Trader experience and verification](PHASE18.md) covers stale evidence isolation, replay availability, spread provenance, navigation, chart labels, seven demonstration topics, strategy comparison, assistant context and frozen Lab reporting. Phase 17.1 acquisition remains deferred. No forecast or trading changes.

726 backend tests passed with one expected failure and one Starlette deprecation warning. All 25 Chrome tests passed. TypeScript, production build, schema 84a001, isolated PostgreSQL ledger rollback and frozen S8.4.1 digest passed. All 32 production after views fit the viewport. The dashboard is online with feed and latency degradation. Active-market validation remains pending.

## Phase 19 · Local agent orchestration

Implemented nine deterministic roles, 19 read-only tools, request-local evidence and bounded review. See [architecture](MULTI_AGENT_ARCHITECTURE.md) and [evaluation](AGENT_EVALUATION.md). The risk gate blocked current market conclusions during the production Chrome check. Session verification and latency remain degraded. The frozen simulation fingerprint mismatch still withholds the registered costs report. No study pin or experiment was changed.

752 backend tests passed with one expected failure and a Starlette deprecation warning. All 27 Chrome tests, the production frontend build and isolated PostgreSQL rollback passed. The S8.4.1 digest matched. A non-listening web child held open browser streams during guarded restart. Only that web child was terminated after graceful shutdown stalled. The guardian restored the listener and the issuer and review workers remained online.
