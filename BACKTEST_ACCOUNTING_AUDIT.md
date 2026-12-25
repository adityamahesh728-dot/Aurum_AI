# Simulation accounting audit

The original engines and price assumptions remain frozen. Run test_fills and test_timeout_cashflow in backend/tests/test_independent14.py. For each side, test 11 opening prices times six symmetric ranges. The independent oracle converts to signed distance from entry, with loss boundary −2 and gain +3. It applies opening gap priority before range checks and retains ambiguity when both barriers are touched. All 132 comparisons and both tick-rounding directions passed.

Two one-unit synthetic timeout examples move the bid one unit favorably. Deduct 0.15 assumed spread, 0.04 combined slippage and 0.08 fee. Both sides returned 0.73 net and 0.365R on initial risk 2. Moving availability one second beyond the first available opening excludes entry. The independent cumulative path 2, 1, −2, 0, −1, 3 gives maximum drawdown 4.

execution.simulate uses the subsequent opening, one adverse side adjustment, adverse grid rounding and a fixed scenario spread. Lower candles resolve ambiguity only with matching envelope and contiguous endpoints. Insufficient future bars, broken sequences and unknown financing across rollover cause censoring. An unresolved within-bar order retains adverse and favorable bounds. The exit timestamp is the resolving unit end. Do not infer precise fill times.

Review statistics.path and run together for capital chronology, concurrent exposure, repeated rules and outliers. Existing regression tests cover overlap and risk constraints. No independent full portfolio re-simulation or outlier robustness estimate was produced. Previous negative results in BACKTEST_VALIDATION.md and STRATEGY_ROBUSTNESS.md stand.

The validated 23 December MetaQuotes-Demo diagnostic reported 0.01 tick size, two digits and a 15-point snapshot spread. Commission is unverified. One diagnostic cannot reconstruct historical asks, variable spreads, commissions, financing or fill slippage. No historical cost inputs replaced.
