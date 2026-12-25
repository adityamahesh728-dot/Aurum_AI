# Market structure S6.5

Open [Market Structure](http://127.0.0.1:5173/#structure). Start with strict M15, switch presets or individual drawings, then select a timeline record to inspect its evidence. Set the UTC replay cutoff before comparing frames. Steps advance nominal intervals, including across closures. D1 remains disabled.

## Confirmed levels

Reuse Phase 4 swing eligibility. Internal pivots need two bars on either side by default. External pivots double sensitivity and retain major swings (prominence at least 1.5 ATR). Compare each confirmed pivot to the previous same-side pivot in its layer. With price change d and tolerance max(0.01, 0.15 × confirmation ATR), absolute d within tolerance means EQH or EQL. Above tolerance, positive changes give HH or HL, negative changes LH or LL. The first anchor has no comparison. For example with ATR 2, highs 3500 and 3500.25 are equal under this convention.

```
left left pivot right right → confirmation close → eligible reference
 HH + HL → bullish → break above high → bullish BOS
                   → break below protected low → bearish CHoCH
                        → fresh low → break below it → bearish trend
```

LL and LH seed the opposite trend. Seed levels must remain unconsumed. Protect the opposing swing, tighten with structure and refresh on continuation. Test old levels before admitting newly confirmed pivots. For direction s = ±1 require s(close − level) > buffer × previous ATR for 1–3 consecutive closes, freezing the initial pad. A wick alone cannot confirm. Losing the threshold interrupts a pending sequence. Consume the level once confirmed. Watch ten bars for a retest into the band or failure through the opposite buffer. A failure remains linked to the original event.

CHoCH clears the prior trend. MSS requires displacement on that CHoCH. Trend confirmation requires a fresh reference after the change and a subsequent directional break. Other range breaks provide insufficient reversal evidence. The conventions can lag rapid reversals or overcount noise at low sensitivity.

## Displacement and context

Require absolute body ≥ 1.1 prior ATR, range ≥ 1.3 times the prior 20-range median, body/range ≥ 0.65 and directional close location ≥ 0.80, measured from low for up and high for down. Relative tick volume and directional streak add context. A long wick can enlarge range without displacement. A buffered structural close can occur on a small body.

Latest distinct internal high H and low L with H > L define position (close − L)/(H − L). Preserve outside values. For L=3500, H=3520 and close=3515, position 0.75 lies in premium above equilibrium 3510. Discount lies below midpoint. Both are descriptive. Fibonacci uses the shared Phase 3 function in anchor order.

Inspect references to previous Phase 4 zones, Fibonacci, coincident pattern breaks, momentum and tick activity together. Shared movement IDs identify dependent observations. The matrix compares closed frames at one cutoff. Contradictions remain visible. No voting or trading inference follows.

**Interview — Why delay a pivot?** Changing the right-hand bars can remove it before confirmation. Store both timestamps to preserve causality.

**Viva — Can a trend disappear without reversing?** Yes. A protected-level violation can leave structure undecided.

See [API and complexity](STRUCTURE_API.md), [liquidity](LIQUIDITY_ANALYSIS.md), [gaps](FAIR_VALUE_GAPS.md), [blocks](ORDER_BLOCKS.md) and [observations](STRUCTURE_VALIDATION.md).

The [Phase 6.5 initialization change](MARKET_SNAPSHOT.md) preserves confirmed context across former 512-slot boundaries. The Phase 6 validation report documents the earlier S6.1 reference window.
