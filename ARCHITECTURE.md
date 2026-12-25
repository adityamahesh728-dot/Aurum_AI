# Architecture

## Implemented boundaries

```text
backend/
  app/main.py          FastAPI transport, size guard, response metadata
  app/market.py        UTC normalization, candle invariants, synthetic generator
  tests/test_api.py    HTTP contract and export round-trip tests
scripts/export_demo.py Reproducible labelled CSV fixture
frontend/
  src/main.tsx         Workspace selection and preview uploads
  src/Dashboard.tsx    Shared summaries and recent candles
  src/History.tsx      Monitoring, historical range queries and replay
  src/Chart.tsx        Lightweight Charts lifecycle, zoom and cursor
  src/style.css        Tailwind and dark theme
  dashboard.spec.ts    Chrome workflow through Vite and FastAPI
  *.config.ts          Local proxy and browser test process management
requirements.txt       Direct dependencies and compatible ranges
requirements.lock      Resolved Python environment
```

GET /api/demo and multipart POST /api/import (field file) return symbol, source, live=false and ascending bars. Each bar carries Unix seconds and four prices. Sources are synthetic, synthetic_csv or unverified. Import errors use HTTP 422 for invalid rows and 413 for oversized files. The handler bounds reads after multipart parsing. Deploying beyond localhost would require authentication and request limits before parsing.

The parser checks each record against the preceding time in one pass. A strict CSV reader keeps duplicate headers and malformed rows detectable before any dataframe conversion. Parsing and chart storage use linear memory. The application keeps no uploaded history on the server after a request. Multipart processing can use temporary files. Each browser replaces its snapshot only after success.

Period change equals final close minus first open. Percentage divides by first open. The range marker measures last close relative to period low and high, centered for a flat range. These are descriptive statistics. Hover changes only the selected candle. Chart cleanup removes listeners and canvas on dataset changes.

## Phase 2 storage and stream

```text
MT5 demo → mt5/AurumExport.mq5 → closed M1 files + separate quote
           backend/app/worker.py → ingest.py → sessions.py
                      ↓                         ↓
            quotes + imports         M1 + complete aggregates
                      ↘   PostgreSQL / storage.py   ↙
                       api.py + quality.py
                        ↓              ↓
                     monitor       history / replay
```

- **storage.py and migrations/** define SQLAlchemy Core tables and Alembic schema changes. A composite key supports indexed interval reads and separates generated fixtures. The API stays usable for previews without a database.
- **worker.py** consumes only published files. A transaction commits before archival. A crash between these operations may repeat a batch. Immutable keys and value comparison make reprocessing safe. A per-broker PostgreSQL advisory lock serializes candle writes. A single worker owns quotes.
- **ingest.py and sessions.py** validate a full batch and materialize complete frames within the same transaction. An affected anchor day is read at a time. Cached schedules avoid regenerating every minute for each arriving candle. Gaps withhold dependent aggregates until backfill. Conflicts are quarantined, never silently overwritten.
- **quality.py** compares observed M1 timestamps against elapsed scheduled minutes. Quote freshness, transport heartbeat and market hours are distinct checks. Source attestation is manual.
- **api.py** serves ascending keyset pages. Database replay reads one completed bar at a time without total counts or future timestamps. Preview replay retains the already loaded file in browser memory but gives only the revealed prefix to Dashboard. Monitor queries and full-period analytics are unmounted during replay. This is a market-time simulation, not a reconstruction of original publication delays.

See [API contract](DATA_DICTIONARY.md), [calendar configuration](MT5_SETUP.md) and [quality rules](DATA_QUALITY.md).

## Planned expansion

Keep a modular backend until scaling demands separate workers. Add these packages under backend/app as their phases begin.

| Package | Responsibility and design reason |
|---|---|
| storage extensions | Add versioned corrections and source availability times for as-received replay. |
| aggregation, analytics | Use pandas and NumPy for session-aware bars and trailing windows. Publish confirmed events only when their inputs were available. |
| strategies, replay | Share decision logic between replay and dashboard. Separate simulated fills and costs from signal generation. |
| models, explanations | Fit versioned estimators per chronological fold. Associate feature contributions with the exact input snapshot. |
| context, assistant | Restrict retrieval to timestamped news, past matches and calculated results. Cite supporting records and abstain when missing. |

Future frontend features can move into src/features with shared typed API access under src/api. Keep transport, analytics and chart rendering independently testable.

## Phase 2.2 boundary

scripts/native.py → backend/app/native.py → native_m1 → /api/native → Native.tsx. The archive stores the observed local wall clock, source hash and raw values separately from canonical UTC candles. File validation precedes writes. A per-broker lock and immutable key comparisons protect retries. Explicit evidence permits promotion of a bounded subset through ingest.persist and existing session aggregation. Verification metadata and canonical changes commit together. The EA parser remains separate. Native uploads with all nine columns are blocked on the UTC-only preview endpoint to prevent implicit conversion.

## Diagnostic correction

backend/app/diagnostics.py validates terminal observations separately from the EA importer. scripts/reconcile_demo.py is scoped to the local reviewed manifest and original source hash. A mismatch in broker, clock, quote, session, finality, consensus or archived values stops the diagnostic promotion. A transaction links source rows to UTC and materializes eligible candles. The native table retains the original OHLCV including the partial final minute. Its verified_utc denotes the mapping to the canonical observation. GET /api/native renders the completed final bar, identifies the change and retains broker-time labels. The market-data API uses canonical UTC candles.

Run `.venv/bin/python -m scripts.reconcile_demo` for read-only source validation. The reviewed --apply path is idempotent. Run `.venv/bin/python -m scripts.check_demo` to independently compare each stored frame against pandas grouping on a complete winter session grid. The private diagnostics and manifest are under ignored data/diagnostics. The detailed local report is data/reports/diagnostic_reconciliation.md.

## Continuous stream

The MT5 timer publishes immutable closed batches and replaceable snapshots. A single local worker validates broker times and writes PostgreSQL. FastAPI shares snapshots between SSE subscribers to /api/stream. The React Stream view updates the chart independently of replay and preview. Partial higher frames require a consecutive closed M1 prefix plus the current provisional minute. Reconnects refresh the chart from storage. The local supervisor runs one API process and one ingestion worker.

## Reliability

GET /api/reliability reports broker-only closed counts, last successful insertion, duplicate inputs skipped, heartbeat freshness, current native snapshot availability and a bounded M1 coverage check. React refreshes these aggregates every ten seconds alongside the faster SSE stream. The worker independently journals one UTC sample per observed minute in ignored local storage. This remains available for review after restart. No tick or session events are reconstructed while the worker is offline.

## Closed-bar analytics

The analysis package separates trailing numeric kernels, deterministic evidence rules and time-bounded FastAPI reads. Technical.tsx uses SSE for invalidation and requests a common cutoff across frames. Existing replay remains a separate workspace. [Technical Intelligence](TECHNICAL_ANALYSIS.md) documents cache keys, projections and historical semantics.

## Zone intelligence

The zones package reuses the broker-scoped continuity segment and trailing indicator kernel. detection.py extracts delayed pivots and density groups. lifecycle.py advances one completed bar at a time. evidence.py separates current heuristics from fixed-window historical measurement. api.py combines independent frames at one cutoff. The React chart redraws a transparent canvas over chart coordinates. The existing M1 SSE channel invalidates the view. Explicit content-addressed snapshots use PostgreSQL revision 40a001. See SUPPORT_RESISTANCE.md.

## Phase 5 · Read-only recognition

The [pattern package](backend/app/patterns) uses the shared analysis segment with an optional lower bound. Existing full-prefix consumers retain the default. Each frame uses closed canonical data through the common cutoff. Phase 4 event logs provide time-filtered zone evidence. Detectors emit geometry, lifecycle projection attaches immutable event timestamps and the evaluation module separately scores future observations already available by the cutoff. The React view uses the existing local SSE signal to refresh the bounded API. Archived server projections are optional local content-addressed gzip files. See [recognition](PATTERN_RECOGNITION.md) for complexity and [API](PATTERN_API.md) for version boundaries. No new database migration, third-party API or trained model.

## Phase 6

The lazy Structure page reads the [bounded structure API](STRUCTURE_API.md). In backend/app/structure, core holds confirmed levels, areas handles spatial proxies, engine advances transitions, report projects evidence and evaluation measures subsequent paths separately. SSE refreshes closed observations and health. Archives are explicit local files. No migration or external service is required.

## Phase 6.5 unified landing page

The React root loads Market Intelligence. Previous hash routes and the explicit #preview path preserve the isolated workspaces. The [snapshot engine](MARKET_SNAPSHOT.md) shares S6.5 initialization with structure, projecting technical, band, pattern and event evidence once per closed prefix. SSE updates quote state independently. Replay uses the same snapshot contract with no stream. [Scenarios](SCENARIO_ENGINE.md) and [priority](EVENT_PRIORITIZATION.md) operate on observations only. No new database tables or external dependencies.

## Phase 7 offline dataset boundary

[Dataset architecture](ML_ARCHITECTURE.md) describes the versioned X7.1 inputs, Y7.2 gross labels and D7.2 manifest. Optional synchronous observers capture zone and structure state after each close. Normal API calls preserve their replay cache behavior. The worker, quote stream and default page never depend on materialization. The read-only lab projects audited local aggregates. [Chronological splits](DATASET_SPLITTING.md) are illustrative and training stays disabled.

## Phase 8.2 offline comparison

scripts/run82.sh scopes the CPU library path and thread limits to a single job. scripts/compare82.py pins the previous publication and LR registry, verifies controls, and passes training-only inputs to scripts/trees82.py. The pilot only receives outer history. Each fold records out-of-sample scores, class order and validation clocks. The registry publishes content-addressed reports after artifact verification. GET /api/ml/comparison exposes aggregate results only. Training and artifact deserialization are unavailable over HTTP.

The frozen feature writer and scripts/observe82.py use separate locks and stores. The observer joins archive metadata to completed capture clocks without inserting candles or forecasts. GET /api/ml/collector returns timing summaries. scripts/increment82.py independently checks incremental single-frame parity with the 18 development sequences. See ADVANCED_MODELS.md and PROSPECTIVE_RELIABILITY.md for the lifecycle.

## Phase 8.3

Offline attribution verifies original model hashes and reconstruction. A separate job fits chronological calibration studies. The report joins them by strict fold and UTC prediction clocks. A content-addressed local registry keeps artifacts outside Git. The browser requests /api/ml/reliability for aggregate diagnostics, /api/ml/attribution for one verified historical observation and /api/ml/opportunities for independent timing counts. Only the strict M15 Lab renders predictions. Model training and pickle loading are unavailable over HTTP. See [engineering notes](EXPLAINABLE_AI.md).

## Phase 8.4

The existing collector supplies dated snapshots. scripts/shadow84.py verifies the active experiment against pinned local inputs, replays completed features, checks feed health and inserts a single PostgreSQL panel with server-owned clocks. Resolution uses the same worker and separate append-only results. scripts/review84.py verifies probability reproduction in another process, writes independent historical explanations and materializes descriptive reports at frozen milestones. Neither worker writes source candles or orders.

GET /api/ml/forward exposes aggregate health, timestamps and completed review checkpoints. GET /api/ml/forward/{timestamp} withholds details until the horizon ends. Only the strict M15 Lab uses these routes. Private model binaries are outside the web root and never loaded by the API. The optional supervisor owns only processes that it starts.

## Phase 9

The strategies package takes a private evidence projection from the unified assembly function. Two signed contexts and 15 frozen specifications share one market cutoff. Scenario arithmetic is conditional. SQLite research observations stay separate from PostgreSQL market storage and the frozen prediction ledger. The public GET and explicit append POST are documented in [Strategy API](STRATEGY_API.md). The UI receives no shadow estimates.

## Phase 10

[BT10.1](BACKTEST_ENGINE.md) reads closed post-protection development segments under a PostgreSQL snapshot. Phase 3–6 observers and frozen S9.1 produce a reusable confirmation stream. A local background process evaluates bounded hypothetical paths, simulated costs, chronological folds and sequence resampling. The React Lab reads local report artifacts. Neither simulated events nor results are written to the market or prospective ledgers.

## Phase 10.1

backend/app/robustness is separate from the frozen backtesting and ML packages. source.py verifies the preregistered manifest and private study identities. variants.py supplies elapsed and target adapters, pre-entry screens and a one-position scheduler. stats.py handles accounting and sequence intervals. study.py enforces the budget, checks reference parity and produces offline reports. api.py exposes only GET endpoints. The dashboard reads saved summaries without launching experiments or observing ML outcomes. See [R10.1](STRATEGY_ROBUSTNESS.md).

## Phase 11

The [assistant](ASSISTANT_ARCHITECTURE.md) reads existing analytical engines through a bounded tool registry. [Evidence contracts](EVIDENCE_GROUNDING.md) separate observations, interpretations, scenarios, limitations and registered research. Replay additionally filters by ingestion time.

## Phase 12 · Local service boundaries

The [service diagram](SERVICE_ARCHITECTURE.md) describes the guarded launcher, private sampler, existing append-only workers and production React mount. [System Health](SYSTEM_HEALTH.md) reads bounded projections. Current diagnostic values have no dependency path into the frozen backtest or issuer.

## Phase 13 read-only projection

GET /api/workspace shares one assembled market snapshot across rule evaluation and evidence families. GET /api/workspace/changes reconstructs two eligible prefixes. Both reuse existing data access and require configured storage. See [comparison limits](MARKET_CHANGE_DETECTION.md). React loads specialist views on demand. The SSE connection supplies updates. Journal storage is separate from PostgreSQL and the prospective ledger. The operations launcher checks for active soak sampling before stopping the web service.

## Phase 14 · independent review

The lazy #validation view exports baseline evidence in the browser. Consent-gated tasks use strict cutoff workspace requests. Responses use origin-local keys under aurum.validation14 with separate blind and guided prefixes. No server write endpoint or new worker is involved.

Audit readers run on demand. scripts.reconcile14 joins terminal observation times to operational panel metadata without forecast payloads. scripts.integrity14 and scripts.zones14 verify distinct post-holdout scopes. scripts.evaluate14 hashes fixed question banks before querying local tools. scripts/trace14.py consumes a single Playwright observation through a pipe. The sampler holds launch.lock for the run and writes private append-only observations in data/ops12. See INDEPENDENT_ENGINEERING_AUDIT.md.

## Phase 15

The production static mount owns the document root. Readiness validates the React entry and assets. SSE uses per-connection sequencing, bounded heartbeat waits and canonical refresh after reconnect. Snapshot identity covers a shared projection. P15.1 reports a parallel tick-grid classification. The assistant remains lexical and local (NLP_ENGINE.md). Optional idle prevention lives in the web process with a foreground mutual exclusion lock. No ledger writes from observation controls.

## H17 research preparation

Native broker-wall batches are content-addressed in an isolated SQLite ledger under ignored data/. This ledger has no link into live forecasting. Separate read-only PostgreSQL scripts compare verified canonical rows and allowed weekly ranges. The pinned development publication is read independently. See PHASE17_RESULTS.md.
