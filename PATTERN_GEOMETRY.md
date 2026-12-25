# Geometry and detector rules

All values below describe defaults. A denotes positive detection ATR14, p the instrument point (0.01), and tolerance T = max(2p, 0.45A). Ordinal index zero is the detection bar when fitting lines. Coordinates in responses use UTC seconds and unrounded prices.

## Pivots and reversals

Reuse the [Phase 4 swing rule](ZONE_DETECTION.md) with two bars on each side and 0.35 ATR prominence by default. Keep the more extreme consecutive same-side swing. If one bar is both extremes, discard the ambiguous sequence. Never move the original timestamp of a previously emitted candidate.

~~~text
Double top       H       H        Head and shoulders      H
                  \     /                            H   / \   H
                   \   /                              \ /   \ /
                    L   neckline                       L-----L
Ascending triangle   H---H---H    Channel           /   /
                      / / /                        /   /
                     L L L                        /   /
~~~

For tops H-L-H or H-L-H-L-H, require a preceding six-bar rise of at least A into the first contact. Mirror all inequalities and roles for bottoms and the inverse head. Detection minus first pivot must be 4–80 intervals. Shortest/longest adjacent pivot interval must reach 0.35. Outer extrema differ by at most T. Each peak is at least A above every intervening low. For triples all three peaks span at most T. For shoulders the middle peak exceeds each outer peak by at least 0.75A. A single intervening low supplies a horizontal neckline. Two define a line with absolute slope at most 0.25A per bar. The extreme-to-neckline distance at detection must exceed or equal 0.5A. The neckline is the confirmation side, the extreme is the invalidation side.

Rounding bottom uses 24 closes on equally spaced x in [−1,1]. Fit y = ax² + bx + c by least squares. Require a prior six-bar fall of at least A, positive a ≥ 1.5A, close span ≥ 2A, absolute vertex location |−b/(2a)| ≤ 0.22, R² ≥ 0.82 and rim difference ≤ max(2p,0.90A). Reverse curvature and trend for a top. Curvature evidence is 2a/A. Use close extrema as boundaries. A fitted curve alone cannot confirm a reversal.

## Six-contact structures

Fit upper U and lower L to three independent alternating highs and lows each. Slope equals centered covariance divided by index variance. Intercept is mean price minus slope times mean index. Maximum absolute residual and maximum premature close overshoot must each be ≤ T. The first contact precedes recognition by n = 8–80 intervals. Width W = (U−L)/A must start at least 1 and end at least 0.35. Formation height uses the full observed high-low span divided by A.

Let a and b be upper and lower slopes divided by A. Flat threshold F = max(0.035,p/(An)). Parallel means |a−b| ≤ F. For b > a the intersection is W/(b−a) bars ahead. Otherwise the lines are parallel or diverging and no forward apex is assumed. Compression equals one minus final/initial width. Converging patterns require at least 20% compression and an apex within 3n. Maturity = n/(n + bars to apex).

| Shape | Boundary rule | Context and conventional bias |
|---|---|---|
| Rectangle | Parallel and both absolute slopes ≤ F | Neutral |
| Ascending / descending channel | Parallel same-sign slopes each steeper than F | Direction of slope |
| Bull / bear flag | Channel opposite pole | Direction of pole |
| Ascending triangle | Flat upper, lower > F | Up |
| Descending triangle | Flat lower, upper < −F | Down |
| Symmetrical triangle | Upper < −F and lower > F | Neutral without pole |
| Bullish / bearish pennant | Symmetrical with pole | Direction of pole |
| Rising / falling wedge | Converging same-sign slopes outside flat cases | Prior eight-bar move ≥ A in slope direction, bias opposite |

Pole magnitude is absolute close displacement over the eight bars ending at the first pivot divided by A. Require magnitude ≥ 3, at most 30 consolidation intervals and worst opposing contact displacement from the first close ≤ 65% of the pole. The fitted boundaries govern either breakout direction, even for wedges. No future prices are drawn. [Lifecycle rules](PATTERN_RECOGNITION.md) define confirmation, failure and expiry for every family.

## Candles

Use at least nine input bars and warmed ATR. Reject last range below max(p,0.15A). Body is absolute close minus open, range high minus low, upper shadow high minus body high and lower shadow body low minus low. Body fraction q divides by range. Longest wick divided by body is null when body is zero. The current candle must have positive range. For directional reversal context compare the close immediately before the formation to five bars earlier. Require at least 0.6A opposite the proposed direction where specified.

| Geometry | Exact rule |
|---|---|
| Doji | q ≤ 0.10. Dragonfly if upper shadow ≤ 10% of range, gravestone if lower ≤ 10%, otherwise ordinary |
| Hammer / hanging man | 0.10 < q ≤ 0.35, lower wick ≥ two bodies and upper ≤ 12% of range. Prior decline / advance respectively |
| Inverted hammer / shooting star | Mirror the wick geometry. Prior decline / advance respectively |
| Bullish / bearish pin bar | Same small body interval. Directional close, rejection wick ≥ 60%, opposite ≤ 18% |
| Spinning top | Same body interval, both shadows ≥ 22% |
| Marubozu | q ≥ 0.90. Bias follows body |
| Inside / outside bar | Both extremes strictly contained / strictly enclosing |
| Bullish / bearish engulfing | Opposite bodies, current fully contains previous and is larger. Reversal context |
| Bullish / bearish harami | Opposite bodies with strict current containment. Previous body ≥ half range. Reversal context |
| Morning / evening star | First opposing body ≥ 0.5A, middle ≤ 35% of first and closes on original side of first midpoint. Final directional q ≥ 0.5 closes through midpoint. Reversal context |
| Three white soldiers / three black crows | Three directional bodies each ≥ max(0.3A,60% of own range), advancing closes, later opens in previous bodies. Reversal context |
| Tweezer bottom / top | Opposite bodies with lows / highs separated by ≤ max(p,0.1A). Reversal context |

No mandatory overnight gap is imposed on intraday gold. Body containment and midpoint conditions replace gap tests. Use extremes of all participating candles as confirmation boundaries. A candle's traditional label never overrides the actual close direction.

**Viva — Why normalize by ATR and point size?** ATR scales tolerance with observed volatility. The point floor avoids requiring price precision finer than the instrument.
