# Potential liquidity zone

OHLC identifies price references only. Neither stops nor hidden orders are observable. Use recent confirmed highs for buy-side references and lows for sell-side references. Major unbroken extremes provide wider context. Session extremes require approved complete calendar coverage. Unverified days cannot supply them.

Group same-side references from the trailing 60-bar pivot window using Phase 4 distance clustering (0.15 median ATR radius, 0.30 ATR span bound). Pad extremes by 0.075 confirmation ATR with a point floor. Retain distinct references, prominence, age and interactions. Multiple recognitions may overlap. Also check ten contiguous bars spanning at most two ATR for repeated boundary contacts separated by at least three bars.

```
prior outer edge → wick → candidate → later close inside → rejection
                                   → buffered escape → breakout → possible failure
                                   → window ends → unresolved
```

For upper edge U, penetration = high − U and wick = high − max(open,close). Mirror below with lower edge − low and min(open,close) − low. Require at least 0.10 and 0.20 prior ATR respectively. Check subsequent closes through the edge for reclaim within three bars by default. A close beyond the breakout buffer (0.15 ATR default) supports escape. Track subsequent failed escapes and displacement separately.

Illustration with U=3500 and ATR=2, high 3500.6 and body top 3500.1 give penetration 0.30 ATR and wick 0.25 ATR. A later close at 3499.9 supplies rejection evidence only then. Wide spreads and thin quotations can produce this geometry.

**Interview — Why keep unresolved events?** Dropping them would select only paths with decisive follow-through.

**Viva — Does an equal high prove stop placement?** No. The tolerance groups observed prices only.
