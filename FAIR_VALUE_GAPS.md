# Fair value gaps

```
A high ─────────┐
                │ bullish interval after B moves up
C low  ─────────┘  available at C close
```

Require three contiguous completed bars and a warmed ATR baseline. Bullish requires Lc > Ha with interval [Ha,Lc]. Bearish requires Hc < La with interval [Hc,La]. Equality, session jumps and missing bars fail. Optionally require displacement on B. For bounds l,h report width h−l, width/ATR and midpoint (h+l)/2.

For intersecting later bars accumulate maximum penetration clipped to [0,1], using (h−low)/(h−l) bullish or (high−l)/(h−l) bearish. For example a bullish interval [3500,3502] reached at 3501 has 50% penetration. Track formation, active status, partial fill, midpoint and full fill. A close through the far edge invalidates with priority. Lifetime defaults to 60 bars. Keep formation evidence intact.

**Interview — Why test intersection?** A price jump can skip the entire interval.

**Viva — Must price return?** No. Even observed penetration gives no intrabar sequence or execution evidence.
