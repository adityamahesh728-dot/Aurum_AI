# Roadmap

## 1 · Historical preview — implemented

Read-only CSV validation, deterministic demo, interactive dashboard and automated tests. See PROGRESS.md for verification limits.

## 2 · Validate market history and feed health — winter import reconciled, stream exercised, calendar and long-duration checks pending

- Obtain a real XAUUSD demo export and reference candles. Record provider, broker timezone history, price precision, session calendar and file provenance.
- Add SQLAlchemy migrations and PostgreSQL storage. Test repeat imports, conflicting revisions, missing rows and restart recovery. Keep synthetic datasets isolated.
- Build closed-bar M1, M5, M15, H1, H4 and D1 aggregation. Check OHLC against broker exports around weekends, daylight saving transitions and session boundaries. Flag incomplete intervals.
- Evaluate read-only demo data transport compatible with macOS. Track heartbeat, last observation and expected market sessions. Show disconnected, stale and closed states separately. Suppress decisions on unhealthy inputs.

Exit when reconciliation is documented, discrepancies accounted for, replay is reproducible and interruption tests pass. No model training in this phase.

## 3 · Explainable analytics

Technical Intelligence is implemented for the scoped indicator, event and retracement brief. The remaining advanced chart pattern and zone work below is deferred.

Implement EMA, RSI, MACD, ATR, ADX, Bollinger Bands, VWAP with documented volume semantics and Fibonacci levels. Check warm-up and reference calculations. Cluster confirmed swings into ATR-scaled support and resistance zones using SciPy or scikit-learn.

Define double tops and bottoms, head and shoulders, triangles, flags, channels, wedges and candle patterns. Add BOS, CHoCH, sweeps, fair value gaps, supply and demand zones and order blocks. Store confirmation time separately from pattern origin. Appending future candles must leave earlier outputs unchanged.

## 4 · Strategy evaluation

Test breakout retests, trend pullbacks, mean reversion, liquidity sweeps and momentum against simple baselines. Include NO TRADE and explain each rule. Simulate next eligible fills, spreads, slippage, fees and drawdowns. Validate with chronological walk-forward replay.

## 5 · Machine learning after validation

Compare logistic regression, random forest and XGBoost for direction, regime, breakout and strategy outcomes. Define horizons, purge overlapping labels, fit transformations only on training windows and reserve a final untouched period. Evaluate calibration and out-of-sample results. Use SHAP for attribution. Consider PyTorch only after measurable baseline comparisons.

## 6 · Context and real-time workspace

Add release-time economic calendar and news, strictly historical similarity search and a grounded chatbot with evidence links. Stream read-only dashboard updates with freshness indicators and auditable explanations. No order execution.

## Remaining reliability gates

Review actual close and reopen observations including a weekend, terminal network recovery, dated holiday schedules and offset transitions. Native intraday spreads reconciled in Phase 3. Direct MT5 study comparison remains pending. Keep D1 disabled and avoid session-sensitive analytics until those calendar questions are resolved.

## Phase 4 · Support and resistance delivered

The Phase 4 support and resistance brief supersedes the earlier phase numbering for strategy work. Zone detection, scoring, replay and descriptive outcome measurement are implemented. The 120-point indicator comparison is documented in ZONE_VALIDATION.md. Remaining work includes dated session evidence and expanded verified history. No strategy evaluation, trade automation or model training was started.

## Phase 5 · Deterministic chart recognition delivered

The current brief supersedes the earlier proposed numbering for learning work. [Pattern Intelligence](PATTERN_RECOGNITION.md) covers deterministic geometry, candle context, replay, confluence and censored outcomes. The remaining validation work consists of independent annotations, additional observed examples, prospective testing and continued session evidence collection. No training, Phase 6 work or execution is enabled.

## Phase 6 implementation milestone

Structure, liquidity proxies, replay and descriptive studies are implemented. Broader pre-holdout samples, independent labels for rare formations, long-context comparisons and richer H1/H4 coverage remain validation work. D1 stays disabled. Phase 7 has not started.

## Phase 6.5 delivery

Unified briefing, ladder, matrix, timeline and replay shipped with full continuity initialization and local display ranking. Longer research-mode performance profiling and independent scenario validation remain open. Keep D1, automated execution and training disabled. Phase 7 has not started.

## Phase 7 milestone

[Eligibility review](ML_READINESS.md), [features](FEATURE_ENGINEERING.md), [dictionary](FEATURE_DICTIONARY.md), [targets](TARGET_LABELS.md), purged split infrastructure, private feature store and the lab are implemented. Remaining gates include stronger independent historical coverage, adequate regime samples, task approval and a frozen prospective protocol. Phase 8 has not started.

## Phase 8.2 status

Constrained CPU comparison and latency instrumentation completed. Retain historical frequency as a research reference. Require sustained on-time collection, independent future coverage and an approved evaluation protocol before reconsidering forecasts. No deployment, automated trading or Phase 8.3 work is authorized.

## Phase 8.3 status

Historical SHAP, probability calibration, disagreement, drift monitoring, observation accounting and the Lab are implemented. Independent forward testing remains blocked. Additional on-time coverage and substantially more independent sequences are required before reviewing calibration or abstention criteria. Phase 8.4 has not started.

## Phase 8.4 status

The first prospective shadow protocol is active for observation only. Continue collecting genuine future evidence. Review matched descriptive results at 50, 100, 250 and 500 resolved origins. Observe natural recovery and market reopening over time. No independent advantage has been established. Explicit review remains required.

## 9 · Strategy Intelligence

S9.1 supports 15 observational definitions, evidence review, replay and explicit research capture. Continue forward observation independently. Verify session days and longer lifecycle coverage.

## 10 · Cost-aware historical simulation

BT10.1 development study completed. Preserve current rules and prospective collection. Execution specifications, actual historical tick paths, extended strict history and independent validation remain open. No deployment, optimization, retraining or Phase 11 work authorized.

## 10.1 · Robustness and controlled sensitivity

Completed the preregistered sensitivity study on the previously explored month. Withheld optimization because the data cannot support a separate selection and evaluation split with adequate coverage. The existing forward protocol continues unchanged. Current broker specifications could clarify price assumptions but cannot reconstruct historical fills. Phase 11 remains unstarted.

## Phase 11 · Local conversation

Deterministic assistant delivered with replay and evidence inspection. Pending checks include a separately approved local model benchmark, broader independent language evaluation and the manual MT5 diagnostic. Phase 12 remains unstarted.

## Phase 12 · Local deployment

Canonical local service and operational monitoring verified in short runs. Longer awake coverage, orderly host restart and disaster recovery on another machine remain outstanding. Financial deployment remains blocked. Phase 13 has not started.

## Phase 13 follow-up

Workspace implemented. Repeat uninterrupted endurance sampling, investigate missed collection deadlines without changing eligibility and conduct the [human usability protocol](USABILITY_TESTING.md). Keep experimental results private.

## Phase 14 · outstanding validation gates

Preserve the frozen experiment and failed pattern case. Review the 10% boundary under a separate future version. Prioritize sleep-aware collection, clarification of unsupported questions, complete conflict summaries, independent annotation and longer nonoverlapping zone samples. Conduct a 24-hour observation with closure and reopening evidence. Local inference and model promotion remain blocked. No next phase authorized by this audit.

Phase 15 retains independent human review, coverage recovery, sustained availability and the 100-origin authorized review as outstanding gates. No promotion or Phase 16 work.
