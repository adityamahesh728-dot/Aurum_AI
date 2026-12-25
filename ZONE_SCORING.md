# Evidence score

Each component is normalized to [0,1]. Multiply by its point weight and sum. Weighted contributions are rounded to three decimals, the total to two. The score is a descriptive heuristic. It has no calibrated relationship to future reversals.

| Component | Points | Definition |
|---|---:|---|
| Independent tests | 25 | min(n/4,1) / (1 + 0.15 max(0,n−4)). Extra tests beyond four reduce this component. |
| Rejection | 20 | Mean of min(1, reaction ATR / 2). Seed reaction uses excursion on the confirmed right side only. Later tests use positive departure beyond the near edge in ATR, including a subsequent observed departure while Testing. |
| Frame | 20 | Maximum configured weight of the source and same-role overlapping eligible frames. Suspended peers contribute no reinforcement. |
| Recency | 15 | max(0,1 − elapsed source bars since last contact / expiry). |
| Tick activity | 10 | Mean of min(1, relative tick volume / 2). Relative volume compares with the preceding 20 bars. Missing activity gives no evidence points. |
| Structure | 10 | Fraction of major anchor swings plus 0.25 per observed reversal, capped at one. |

ZONE_POLICY.weights defaults to [25,20,20,15,10,10] in this order and must sum to 100. frame_weights is [0.15,0.30,0.50,0.75,1] for M1 through H4. Weak scores are below 40, Moderate starts at 40, Strong at 60 and Very strong at 80. These cutoffs are descriptive design choices.

Bands overlap when their closed intervals intersect. Count touches on the original frame only. Use the highest corroborating frame weight once. The table retains identities, including opposite-role overlaps. Nearest cards collapse overlapping same-role bands in increasing edge distance, breaking ties by score and ID. Broken or retesting bands are excluded from nearest cards. A role reversal retains the original identity and history.

Distance in USD is max(lower − close, close − upper, 0). Percentage divides that value by the selected close and multiplies by 100. ATR units divide by selected-frame ATR. Null denominators remain unavailable. An inside close has zero distance. Approaching in the proximity table requires decreasing distance inside one ATR. A lifecycle approach state instead uses the source frame's approach radius. The strongest nearby band maximizes score within four selected-frame ATR.

## Viva questions

**Why a maximum across frames?** The same underlying M1 interaction can appear on several aggregated charts. Summing reaction counts would multiply one observation.

**Can a strong zone break?** Yes. Strength describes existing evidence only. A later close can still produce a confirmed break.

**Can a future reaction change an archived score?** No. Only information available by the selected close is included. The outcome evaluator never feeds back into scoring.
