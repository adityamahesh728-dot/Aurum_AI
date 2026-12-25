# Event prioritization

Rank four hours of available transitions from the five aligned continuity segments. The timeline independently filters the raw transitions by the chosen interval. Events carry confirmation or state-transition timestamps. Pattern transitions use their recorded quality at that time. Zone transitions use the recorded touch count. Retain exact event records in their source modules.

For age a seconds, source interval F minutes, selected close P, event level L and selected positive ATR A, add these terms.

|Term|Points|
|---|---|
|Recency|30 / (1 + a / (600 F))|
|Proximity|20 / (1 + abs(P − L) / A), zero when A is unavailable|
|Selected frame|12 for a match|
|Significance|20 for structural breaks, sweep, MSS, block or FVG, 8 for a pivot, otherwise zero|
|Confirmation|10 for recognized confirmed states|
|Quality|0.08 × historical pattern quality or 0.08 × min(100, 25 × recorded touches) for zones|

Use the recorded level, pivot price or midpoint when available and otherwise event close. Round totals to one decimal. Sort descending, then newest and stable ID. Resolve parent links to the lifecycle root. Keep at most five with distinct roots and confirmation timestamps. The row expands to show each term.

For illustration, a ten-bar-old confirmed BOS on the selected frame one ATR away scores 15 + 10 + 12 + 20 + 10 = 67 points. This deterministic ordering was chosen for display. It has no calibrated relationship to outcomes. Same-close suppression can hide independent coincident observations. Different closes can still reflect one move. Recent changes retains suppressed rows for inspection. Change history cannot span an unresolved continuity reset in the same frame.

**Viva — Why preserve the unfiltered timeline?** Ranking is a lossy presentation step. Auditing transitions requires access to candidates, failures and the events that outranked them.
