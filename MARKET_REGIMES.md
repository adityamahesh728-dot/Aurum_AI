# Direction, strength and market regimes

These are deterministic descriptions with no calibrated probability or expected return. The settings below are defaults. Configure a partial JSON object in the private .env and restart the API. Unknown keys, nonfinite numbers and inverted thresholds are rejected.

```dotenv
ANALYSIS_RULES='{"low_rsi":30,"high_rsi":70,"adx_weak":20,"adx_strong":25,"quiet":20,"extreme":80,"rank_window":50,"pivot":2,"volume_spike":2,"direction":2,"strong":5}'
```

## Direction and trend strength

Each of six comparisons contributes +1, 0 or −1. Compare close to EMA20, EMA20 to EMA50, EMA20 change to zero, positive DI to negative DI, MACD histogram to zero and confirmed highs and lows to their respective predecessors. Both highs and lows must rise for positive structure or fall for negative structure. Mixed structure contributes zero. Missing structure abstains. The first five comparisons must all exist.

A sum of at least 5 is Strong bullish. From 2 to below 5 is Bullish. Absolute scores below 2 are Neutral. Negative thresholds mirror the positive side. This tally expresses directional agreement among correlated observations. ADX independently measures trend strength. Below 20 is Weak, 20 to below 25 is Developing and 25 or higher is Strong. The summary compares DI leadership with EMA20 slope as supporting evidence. A strongly aligned direction can coexist with weak ADX.

Positive and negative histogram readings determine momentum. Higher and shorter frame comparisons use the selected frame as the reference. Only timely, classified, non-neutral directions agree or conflict. Unavailable or late frames do not vote. A conflict describes opposing movements at different horizons. It supplies no reversal prediction.

## Ordered regime rules

Require direction, ADX and both ATR and band width ranks. Evaluate in order and stop on the first match.

1. **High-volatility expansion** requires both ranks at or above extreme.
2. **Potential breakout** requires width at or below quiet and a close strictly beyond either band. Await follow-through.
3. **Low-volatility consolidation** requires both ranks at or below quiet.
4. **Trending upward or downward** requires strong ADX and non-neutral direction with matching EMA20 slope and confirmed structure.
5. **Range-bound** requires weak ADX and confirmed mixed structure.
6. **Uncertain** covers missing evidence and conflicting conditions.

## Event semantics

Strict transitions through equality count on the first bar strictly beyond a comparator. EMA crosses compare 9 to 20. Golden and death crosses compare SMA50 to SMA200. MACD crosses compare the line to signal. Histogram sign changes are separately named momentum shifts and can coincide with MACD crosses. RSI events include upward and downward crossings of each configured level.

Squeeze and expansion occur on entry into the lower and upper width tails. Volatility spike uses entry into the upper ATR tail. Activity spike uses entry into the configured relative tick threshold. Persistent conditions do not fire each bar. Bullish divergence requires a lower confirmed low with higher RSI at the pivot. Bearish divergence requires a higher confirmed high with lower RSI. Compare consecutive same-kind pivots. Both oscillator observations must exist. Confirmation time is the second swing's confirmation close. No event is a trading instruction.
