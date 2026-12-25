# Conditional scenario rules

Use the latest distinct confirmed internal swing prices H and L and completed ATR A. Require L ≤ current close ≤ H, H > L and positive A. Otherwise return insufficient evidence. Overdue frames and live requests without verified live status suppress current scenarios. Historical replay uses its own cutoff.

Set b = max(0.01, 0.15 × A), U = H + b and D = L − b. Round only displayed boundaries.

|Hypothesis|Next completed close|Invalidation|
|---|---|---|
|Bullish continuation or reversal|Above U|Below D|
|Bearish continuation or reversal|Below D|Above U|
|Range|Inside [L, H]|Outside [D, U]|

The intermediate strips can remain unresolved. Recompute the conditions at each snapshot. Directional agreement uses internal trend. Report contradictory frames, conflicting pattern breaks and momentum separately. Each hypothesis references the ladder IDs and missing next close. These thresholds describe possible paths. A protected-level change still follows the independent CHoCH rules.

For the reviewed 10:50 UTC strict M15 snapshot the displayed boundaries were 3605.48 and 3588.16. No subsequent close entered their calculation. No probability or trade instruction follows.

**Viva — Why allow insufficient evidence?** A missing pivot or unwarmed ATR leaves a boundary undefined. Inserting an arbitrary price would manufacture information.
