# Project plan

AURUM AI aims to reduce manual chart review for XAUUSD by connecting every future observation to its source bars and decision time. The platform remains read-only, including on demo accounts.

## Phase 1 acceptance

| User need | Evidence |
|---|---|
| Explore without credentials | Offline labelled demo on startup |
| Inspect an export | Valid UTC rows render in chronological order with OHLC crosshair and recent candles |
| Detect unusable inputs | Reject the whole upload with a reason and preserve the last good snapshot |
| Understand scope | Show provenance, offline status and period bounds alongside the chart |
| Reproduce locally | Locked dependencies, backend tests, strict TypeScript build and Chrome workflow |

## Release gates

1. Validate parsing and display with synthetic fixtures. Keep manually supplied exports unverified.
2. Compare real demo exports with terminal reference candles across sessions. Record timezone, gaps and corrections before accepting a data source.
3. Prove point-in-time behavior with replay tests before evaluating strategies. Log data version, parameters, evidence, invalidation reasons and NO TRADE outcomes.
4. Evaluate models only after data and backtest gates pass. Publish fold dates, sample sizes, costs, baselines and uncertainty alongside any metrics.

The maintainer records evidence and open risks in PROGRESS.md after each milestone. No performance or profitability target is assumed.

## Closed-candle readiness

Permit read-only Phase 3 indicator development on complete M1, M5, M15, H1 and eligible H4 windows. Check continuity before warm-up, use closed_at for availability and exclude unresolved boundaries. No daily input, trading, model fitting or assumptions about unobserved spreads.

## Phase 3 delivery

The read-only technical workspace implements numerical studies, descriptive trend and regime rules, confirmed events, swing retracements and matrix alignment. [Validation evidence](INDICATOR_VALIDATION.md) distinguishes numerical examples, terminal bar comparison and direct indicator comparison. Broader patterns, zones, strategies and model fitting remain outside this delivery.
