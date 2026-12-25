# Execution clock and price convention

The verified archive stores terminal OHLC, volume and candle spread. The diagnostic records two digits and point 0.01. No complete historical bid/ask tick paths, chart-mode proof, independent trade tick-size specification, commission schedule, financing history or contract-size evidence were available. Tick ordering cannot be reconstructed from the current quote. BT10.1 **assumes** bid OHLC, an executable 0.01 grid and a modeled ask path. Obtain the terminal's SYMBOL_CHART_MODE, SYMBOL_TRADE_TICK_SIZE, tick history and dated cost specifications before claiming executable fidelity.

Closed candle i becomes observable at its market close. First eligible entry is open of i+1+delay. A contiguous close and next open may have the same epoch. The record indices must differ. Actual ingestion or calculation latency of historical reconstructions is unknown. The simulator rejects opens before supplied availability, invalidated delayed entries, invalid boundaries and missing continuity. The UI delay adds whole bars. No backfilled record proves contemporaneous receipt.

For signed side s equal to +1 or −1, add modeled spread to long entries and short exits. Apply adverse slippage on both sides. Round purchases up and sales down. A stop reached by a gap settles at the crossing opening plus adverse costs. A target gap uses the opening quote with the same cost convention. This assumes liquidity and can overstate limit-order improvement.

When the parent touches a boundary, search complete contiguous M1 children only if their opening, extrema and close reconcile exactly. The first crossing child establishes order. No eligible tick archive was available. A crossing open precedes intrabar extrema. If both barriers remain possible, retain both bounds, use the stop for conservative accounting and tag ambiguous. Exit timestamps denote the end of the resolving bar or child. An interruption or archive end with an open position censors the result. A missing next open at the end remains unresolved. The trade chart shows full archived parent candles through the exit bar. The final bar can include movement after an intrabar fill.

**Hand check.** With entry 100, stop 99 and target 102, a later open at 97 loses 3R before costs. A bar opening at 100 with high 103 and low 98 admits −1R and +2R. A reconciled first child reaching 102 without touching 99 resolves that case in favor of the target.

**Viva — Why keep ambiguous bounds?** OHLC contains extremes without their order. Picking an order systematically can distort reported expectancy.
