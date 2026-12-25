# Phase 18 · Trader experience

Open [AURUM](http://127.0.0.1:8120/). The left rail expands with the panel icon. On a phone the same button opens the drawer. Escape dismisses it. The theme control lives at the bottom. The journal opens in the trader workspace. Saved chart settings and existing hash routes still work.

## Reading the overview

Live analysis requires a live stream, a live workspace snapshot, a completed candle, no snapshot error and a timely selected frame. A disconnected or delayed quote blocks current eligibility. The briefing dates historical readings separately. A schedule alone cannot prove a holiday. The verified-closure label is reserved for explicit confirmation. No new source of closure evidence was added.

Use **View Last Verified Analysis** for a strict historical replay. GET /api/workspace/verified-cutoff examines at most 5,000 most recent eligible completed candles on the requested frame, after the protected interval for MetaQuotes-Demo. It rounds availability up to whole seconds and requires receipt before the next nominal boundary. The original replay query still enforces both ingestion and closure times. This is the last timely snapshot under that policy, not a reconstruction of the newest late bar. A frame without a timely bar can be unavailable.

At verification the last stored M15 close was December 24 at 18:45 UTC. Its December 25 11:43:47 UTC ingestion was almost 17 hours late. Chrome replayed the December 24 18:15 close at 18:15:02 UTC with three bands on each side. Levels show distance from the displayed reference, ATR units, interaction time, validity and observed strength. Select one to highlight it. Use Price Action for pattern anchors and Structure or Liquidity for event evidence. Label density is bounded by zoom and vertical separation. Candles use opening times on the chart and completed close times in the briefing.

## Spread investigation

The retained MetaQuotes-Demo XAUUSD quote.csv and PostgreSQL quote agreed. December 25 01:00:02 broker time mapped to December 24 23:00:02 UTC. AurumExport reads both sides from one MqlTick. The Python worker checks their decimal difference. Ask 3647.83 less bid 3631.39 equals 16.44 USD or 1,644 points at 0.01 USD per point. The heartbeat advanced independently. This was a stale broker-reported observation with no evidence of mixed ticks. It does not establish executable liquidity, why the broker widened the spread or when it normalized. The latest-quote store is not a tick archive.

The unchanged alert threshold is strictly above twice the median spread of 60 recorded M1 bars under the matched broker profile. At inspection 16.44 was 109.6 times 0.15. This is a bar comparison, not a tick percentile. No substitution or cost-model changes.

## College demonstration

Choose **Historical demonstration** on Overview. Each selection opens strict M15 replay with four hours of event history. Read the source frame in the banner. Press **Latest** to leave. These are selected illustrations, not performance samples.

| Topic | Replay cutoff in UTC, December 2026 | Observed evidence |
|---|---|---|
| Trend | 24 Dec 12:17 | M5 trending downward |
| Range, conflicting regimes, confirmation | 23 Dec 16:47 | M5 range and M15 expansion, confirmed M5 shooting star |
| Failure | 23 Dec 10:47 | M1 spinning top failed breakout |
| Liquidity | 23 Dec 08:47 | M5 sweep |
| Quality rejection | 23 Dec 15:47 | All 30 hypotheses blocked |

Timeframe conflict here means divergent regime classifications. A failed breakout is an event classification. Neither is a directional recommendation. The examples require the local eligible records.

## Research and assistant

The compatibility matrix filters 15 rules in two directions and sorts hypotheses by score, name, status or missing requirements. Market fit comes from the existing Regime score component. Selecting a row updates the existing explanation and chart. Rule alignment is not probability. The study column shows pooled historical net R and sample size from GET /api/workspace/study, withheld in replay and research mode. Negative results remain visible.

Assistant context follows its own selected cutoff. Strategy links carry that cutoff, frame and mode. The optional lens checks loopback model availability only when enabled. It stays disabled without a positive check. Availability does not guarantee successful inference.

The Lab separates the frozen feature publication from ongoing canonical collection. Each issued origin produces one forecast per frozen model. At verification 396 forecasts came from 66 origins, with 57 resolved and nine missing. The first 50 resolved origins are the authorized descriptive review. No later outcomes were rescored. Deployment is blocked. See PROSPECTIVE_EXPERIMENT.md for the independent evidence gates.

## Verification

Production Chrome rendered Overview, Strategies, Assistant and Lab at 1440, 1280, 390 and 360 pixels in both themes. Local screenshots live under data/reports/phase18, excluded from Git. To capture a new set, run node check18.mjs review from frontend with the production app running. The original before images reflect the former per-page theme support. Screenshots cover viewports, not entire scrolling pages.

The original web listener stalled while shutting down three existing browser connections. After graceful signals failed, only the confirmed non-listening web child was terminated under the maintenance lock. The guardian restored it. Existing workers and PostgreSQL remained running. Chrome verified the new listener. Feed and latency issues still degrade operational health. A fresh active-market transition and a verified closure remain unobserved.
