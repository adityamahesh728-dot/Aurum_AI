# Forward evaluation

Independent means chronologically unseen at freeze time. Consecutive four-close labels still share three intervals. Report all scored origins and a greedy non-overlapping subset separately. For closes at 10:00, 10:15 and 11:00 the first and last share no future return interval. Two non-overlapping horizons do not guarantee statistically independent market conditions.

Each successful origin yields six forecasts evaluated against the same gross return. Use the stored class order UP, DOWN, NEUTRAL. The direction threshold is ±0.0005, inclusive neutral. A change from 3,000 to 3,003 gives +0.001 and UP. No spread, execution delay, slippage, transaction costs or strategy are modeled by this label.

- Accuracy equals correct top-class choices divided by scored origins. Balanced accuracy averages recalls over represented classes.
- Precision divides true positives by predicted positives. Recall divides by actual positives. Macro F1 averages the three harmonic means. Undefined ratios are scored zero. Confusion rows are realized classes.
- Loss equals −ln(max(p_actual, 1e−15)). Brier sums squared differences between the three probabilities and the one-hot outcome. For UP at (0.5, 0.3, 0.2), loss is about 0.693 and Brier is 0.38.
- Calibration error weights absolute differences between mean top confidence and observed accuracy in ten equal-width bins by bin frequency. Hover over points for counts. Sparse points are exploratory.
- Coverage equals successful panels divided by recorded post-activation opportunities. Timing diagnostics also report all captured feature-only rows since the separate earlier cutoff. Warm-up and timing failures have separate counts.

The background review publishes the first 50, 100, 250 and 500 resolved origins, counting in reference order and stopping at an earlier pending panel. Exclusions never enter the resolved denominator. The review reads up to 5,000 successful origins in order. It writes private checksummed reports. Keep the originals. No repeated optimization, significance stopping or automated promotion. Mean paired loss differences use historical frequency as the control. Negative favors the candidate. With ≥10 UTC days, resample the same entire day blocks 2,000 times, seed 84, for descriptive percentile intervals. Intraday dependence is preserved. Between-day dependence and multiple models remain limitations.

At 50 observations compare frozen numeric input distributions, missing fractions, ATR and return volatility and regime and outcome shares. PSI uses training decile bins with smoothing. KS is the maximum empirical CDF difference. Wasserstein measures movement in feature units. Below 50 finite values per side mark insufficient. At 100 and later, compare the first 50 and latest 50 forecast distributions, mean loss and JS disagreement. The mean of correlated model votes is not independent evidence. No automatic significance, concept drift or retraining claims.

**Viva — Why can frequency win without predicting turning points?** It encodes the class prior. A model making overconfident errors can incur higher loss even with better accuracy.
