# Statistical robustness

The frozen design fixes threshold values with no training or selection. Nested walk-forward optimization was withheld. This single previously examined month cannot support credible tuning and independent final testing. No prospective outcomes enter these computations.

## Dependence and uncertainty

Sort settled outcomes by exit observation, group by continuity segment and resample entire represented groups with replacement. Use 500 NumPy draws at seed 101. Retain chronological order inside each group. The additional A diagnostic resamples adjacent two-group blocks and truncates to the original group count. Each replicate recalculates mean R, realized maximum drawdown and profit factor. Omit the latter interval if any replicate lacks losses. Withhold all intervals below 30 settlements or ten represented groups. Groups themselves can be dependent. The number of greedily nonoverlapping intervals is an exposure diagnostic rather than a statistically independent sample size.

The paired directional control mirrors each signal's sign and distances and uses identical holding and cost policies. Match settled records by original strategy, original side and confirmation. Difference = actual hypothesis R minus mirrored R. Pair counts differ because opposing paths change exposure. Missing pairs can bias this comparison.

| Frame | Settled / nonoverlap proxy | Mean R interval | Two-group interval | DD interval R | PF interval | Paired n | Mean difference and interval R |
|---|---|---|---|---|---|---:|---|
| M15 |227 / 135|−0.234 to +0.089|−0.224 to +0.050|13.14–60.59|0.62–1.18|205|−0.098 [−0.472, +0.316]|
| M5 |663 / 395|−0.133 to +0.057|−0.142 to +0.058|22.10–101.38|0.75–1.12|634|+0.017 [−0.147, +0.194]|
| M1 |2,053 / 1,429|−0.138 to −0.049|−0.129 to −0.055|116.16–294.50|0.75–0.90|2,005|+0.008 [−0.078, +0.101]|

The descriptive M1 mean interval is below zero in both resampling designs. None of the paired intervals excludes zero. A negative result for both directions is compatible with substantial cost drag. The Phase 10 intervals came from a different random-number implementation. Those reports remain unchanged.

## Multiplicity and decision rules

The ceiling is 144 runs × 15 strategies × two sides = 4,320 possible comparison slots. A conservative 0.05 familywise threshold is about 0.00001157. A 500-draw percentile study cannot resolve that threshold. All interval estimates are descriptive. Subgroup slices have no formal discovery claims. A point estimate alone cannot promote a rule.

Apply the following ordered labels to each comparison.

1. INSUFFICIENT DATA when fewer than 30 settlements or ten represented segments.
2. COST SENSITIVE when same-path gross is positive but net is nonpositive, or available adverse costs erase positive reference returns.
3. HISTORICALLY NEGATIVE when the upper descriptive bound is below zero and preceding categories did not apply.
4. RESEARCH CANDIDATE requires at least 100 settlements, a positive lower bound, a positive adverse result and a positive majority of represented sequences. Without an adverse run, candidate status is withheld.
5. AWAITING FORWARD VALIDATION additionally requires independent replication. No such evidence was supplied.
6. HISTORICALLY INCONCLUSIVE covers all other cases.

None grants deployment. The overall M1 A label is cost sensitive because cost attribution takes precedence. This is consistent with its negative net interval. Rule alignment measures technical compatibility and carries no inferred probability.
