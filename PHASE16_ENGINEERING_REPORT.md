# Phase 16 engineering review

Baseline 4d958c0. See [assistant](ASSISTANT_V3_EVALUATION.md), [continuity](SSE_ROOT_CAUSE.md), [memory](MEMORY_PRESSURE_ANALYSIS.md), [collection](FORWARD_COVERAGE_ANALYSIS.md), [historical population](HISTORICAL_EXPANSION_PLAN.md) and [readiness](PROJECT_READINESS.md).

## Production document and browser

Open http://127.0.0.1:8120/. The original cross-site top-level request returned 403 with an empty JSON object because middleware blocked navigation before the static mount. No duplicate API root was needed to reproduce it. Phase 15 allowed only top-level cross-site GET / document navigation, retaining origin protection for APIs, writes and embeds. Explicit API routes precede the final HTML StaticFiles mount. UI routes are hashes. A missing API stays 404.

Direct GET gave 200 text/html with no-store. Uvicorn listener moved from PID 34359 to 39376 during guarded web deployment. Static HTML, JS and CSS registration tested using the production app. Chrome external navigation and reload showed a visible chart and XAUUSD workspace. The desktop capture included price, bias, levels, contradictory evidence and strategy status. Fresh profiles reported zero service workers. All 18 menu destinations were exercised at 1440 and 390 px, zero page exceptions and zero horizontal overflow in the route sweep. This tests rendering, not every control or upstream dataset. Local screenshots remain outside Git.

Run ./status.sh for a real isolated Chrome check. An active sampler deliberately suppresses extra Chrome work and reports unverified. A missing runtime, failed check or absent chart is conservative degradation. Browser verification initially timed out when the translated Python parent launched Chrome through Rosetta. Native ARM launch completed. The cheap guardian build probe alone cannot detect React exceptions. Run node check16.mjs from frontend for the full sweep.

## Phase 14 register reconciliation

IDs match PHASE15_DEFECT_REGISTER.md. Original severities retained.

|ID|Severity|Status and evidence|
|---|---|---|
|01|High|Open. Sleep and late ingestion still select origins. Health distinguishes collection availability from power policy.|
|02|High|Resolved for elapsed accounting. Fixed dual-clock deadlines and missing slots remain in effect. Historical failures preserved.|
|03|High|Resolved for guarded maintenance. Exclusive lock and sampler checks retained. Does not prevent external termination.|
|04|Medium|Resolved in P15.1 only. Grid tests pass. Frozen P5.1 expected failure remains.|
|05|Medium|Partial. All five new refusal cases passed. The grammar cannot certify arbitrary adversarial input.|
|06|Medium|Partial. Prior opposing evidence logic retained. No independent semantic review of every summary.|
|07|Medium|Open. Only 13 matched pairs in prior work. No new predictive interpretation.|
|08|Medium|Open. Heavy system swap remains. Chrome launcher corrected. No optional inference.|
|09|Medium|Partial. Participant-filtered exports retained. Local browser storage still requires private profiles.|
|10|Low|Deferred. TestClient migration warning remains. No dependency change.|
|11|Low|Partial. Strict production build and React boot checks cover used contracts. Mirrored types remain.|
|12|Low|Partial. Transport timing extends provenance. Server sends cannot prove browser paint or native tick generation.|
|13|Informational|Historical. Preserve earlier validation results and date later evidence separately.|

## Checks

701 backend passes, one expected frozen failure and one deprecation warning. 22 Playwright passes including empty-state initialization and historical plot on reload. Isolated PostgreSQL ledger passed and rolled back. TypeScript and production build passed. Existing holdout isolation checks ran with the backend suite. S8.4.1 digest cce9a31e4363199ecd2581da49f6973c5071c8677a5e0105395eda4c72d76c48 unchanged. The later native launcher adjustment was exercised directly with ./status.sh. No financial fits or strategy selection.
