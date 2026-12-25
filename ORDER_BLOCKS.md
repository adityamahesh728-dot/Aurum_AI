# Order block candidates

```
opposite candle → displacement + confirmed break → fresh proxy
                                                  ↓
                              test → partial revisit → mitigation
```

Use the nearest opposite candle in the preceding six contiguous bars. Bullish displacement needs a bearish source and a confirmed upward structural break on the displacement close. Mirror for bearish. Publish once per source only at confirmation. The source alone is insufficient. Record any subsequent associated three-bar gap when available.

For open 3502, close 3501, high 3503, low 3499, bullish range mode gives [3499,3503], body [3501,3502], wick [3499,3502]. Bearish wick mode includes the upper wick. Normalize width by ATR. Track midpoint, intersections and maximum depth as for [gaps](FAIR_VALUE_GAPS.md). Full traversal mitigates. A close below a bullish zone or above a bearish one invalidates. Expire stale areas after the configured lifetime.

**Interview — Why retain the source timestamp separately?** Drawing an earlier candle as an available feature would leak the break.

**Viva — What can produce false positives?** Ordinary volatility can satisfy both gates. This price-action proxy cannot identify participants or institutional intent.
