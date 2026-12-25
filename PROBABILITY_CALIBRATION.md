# Frozen Phase 8.3 calibration plan

Use the primary strict M15 four-close task only, original expanding validation folds on sequences 10–12, 13–15 and 16–18. No recent partition reuse. For each fold reserve the last three training sequences for calibration. Purge by outcome plus 900 seconds before both subsequent partitions. Repeat the 8.2 pilot inside the remaining prefix only. Compare original probabilities of these reduced-history refits to calibrated versions on identical test rows. Keep original full-history scores separate. Use the eight specified models including pattern-only Extra Trees. Compare training-only historical frequencies.

Fixed experimental rules before scoring. Require ≥150 calibration observations, ≥3 sequences and ≥15 per class for temperature and regularized one-vs-rest sigmoid. Isotonic requires ≥1,000 and ≥100 per class. Use ten equal bins, suppress observed frequency below 15 observations and block intervals below five represented sequences. No calibration or abstention promotion. Assess selective coverage on the equal-weight seven-model panel at fixed internal confidence quantiles 0, 25, 50 and 75 percent. No tuning.

## Observed results

Six, nine and twelve earlier sequences provided 409, 619 and 829 fitting rows. The three tails had 210 rows each with class counts UP/DOWN/NEUTRAL of 120/69/21, 83/92/35 and 95/88/27. Each outer fold then had 210 rows. The embargo removed zero boundary rows because complete outcomes already ended before the discontinuities. Each selected boosting count used a further purged inner prefix. No validation labels informed fitting. Isotonic was unsupported throughout.

Temperature uses softmax(log(clipped p)/T) with T minimizing tail log loss on [0.25,10]. For example T=2 reduces an odds ratio of 4 to 2. Sigmoid fits independent regularized logistic mappings to each class log-odds and divides by their sum. Clipping avoids infinite odds. Brier is the mean sum of squared class errors. ECE weights absolute confidence minus observed accuracy by bin count. MCE takes the maximum nonempty-bin error and is sensitive to tiny bins. Class-specific reliability regresses a binary outcome on logit probability for a descriptive slope near one under ideal calibration. These evaluation slopes are never used to correct forecasts.

The Lab uses pooled metrics across 630 rows, so ECE can differ from averages of fold ECE. The diagrams show mean forecast versus realized fraction with sample counts and paired histograms. Sparse bins keep counts but omit rates. Intervals resample whole sequences with replacement 2,000 times, seed 83. These intervals are exploratory and assume independence between sequences. No confidence from random row splits.

The matched frequency loss was 1.01251 versus 1.01470 with the original longer histories. Temperature-scaled RF had the lowest calibrated loss, 1.01517, with paired difference interval −0.01379 to +0.01965 versus matched frequency. Its own raw loss was 1.01473. Its Brier score increased from 0.61685 to 0.61692 despite lower ECE. LR temperature loss fell from 1.15477 to 1.04914 but stayed worse than frequency. There is no supported calibrated winner.

**Viva — Does better ECE guarantee better log loss?** No. Bin errors can cancel while individual probabilities lose sharpness or incur expensive errors.

**Interview — Why block isotonic?** A flexible monotone step function can fit incidental tail variation with just 21 neutral examples in one window.


## Pooled results and descriptive class slopes

| Model | Variant | Loss | Brier | ECE | MCE | 95% loss interval | Slopes UP/DOWN/NEUTRAL |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Cat-G | original | 1.02779 | 0.62613 | 0.04778 | 0.20554 | 1.00139 / 1.05134 | 0.36809 / -0.04185 / -0.76106 |
| Cat-G | raw | 1.01833 | 0.61874 | 0.02774 | 0.16606 | 0.98414 / 1.04880 | 0.55061 / 0.42664 / 0.12899 |
| Cat-G | sigmoid | 1.02834 | 0.62602 | 0.05626 | 0.21625 | 0.99108 / 1.06340 | -0.16290 / 0.19952 / -0.54818 |
| Cat-G | temperature | 1.03589 | 0.62900 | 0.05439 | 0.37715 | 0.99629 / 1.06830 | 0.52755 / 0.48308 / 0.20524 |
| Extra-E | original | 1.01436 | 0.61753 | 0.01868 | 0.01868 | 0.98501 / 1.03786 | -0.24050 / 1.12348 / -0.56217 |
| Extra-E | raw | 1.01124 | 0.61598 | 0.00437 | 0.02957 | 0.98462 / 1.03098 | 0.29975 / 0.81969 / 2.37790 |
| Extra-E | sigmoid | 1.03831 | 0.63481 | 0.09058 | 0.17607 | 1.00022 / 1.07674 | -0.25279 / -0.00516 / -0.51947 |
| Extra-E | temperature | 1.01549 | 0.61772 | 0.00422 | 0.00966 | 0.99322 / 1.03392 | -0.02248 / 0.59606 / -0.44874 |
| Extra-G | original | 1.01895 | 0.62033 | 0.03915 | 0.04968 | 0.98634 / 1.04376 | 0.05555 / -0.09021 / -0.09075 |
| Extra-G | raw | 1.01547 | 0.61830 | 0.03362 | 0.03934 | 0.97828 / 1.04599 | 0.47914 / 0.19053 / 0.22601 |
| Extra-G | sigmoid | 1.03972 | 0.63558 | 0.10461 | 0.39859 | 1.00688 / 1.07516 | -0.40504 / -0.16086 / -0.51974 |
| Extra-G | temperature | 1.01852 | 0.61873 | 0.01254 | 0.39543 | 0.99155 / 1.04121 | 0.36453 / 0.56268 / -0.02156 |
| Hist-G | original | 1.03266 | 0.62734 | 0.05773 | 0.21128 | 0.99188 / 1.06753 | 0.40645 / -0.15405 / -0.43160 |
| Hist-G | raw | 1.03237 | 0.62928 | 0.04446 | 0.72357 | 0.98450 / 1.07406 | 0.12799 / 0.01129 / -0.12542 |
| Hist-G | sigmoid | 1.03663 | 0.63230 | 0.07938 | 0.15334 | 0.99954 / 1.07293 | -0.39772 / 0.01145 / -0.51416 |
| Hist-G | temperature | 1.02508 | 0.62412 | 0.03925 | 0.60657 | 0.99194 / 1.05190 | 0.33476 / -0.05988 / -0.07781 |
| LGB-G | original | 1.03152 | 0.62599 | 0.06685 | 0.31620 | 0.99143 / 1.06649 | 0.47244 / -0.13051 / -0.45908 |
| LGB-G | raw | 1.03104 | 0.62863 | 0.04063 | 0.71819 | 0.98814 / 1.07166 | 0.11337 / 0.03619 / -0.11238 |
| LGB-G | sigmoid | 1.03743 | 0.63310 | 0.07771 | 0.16152 | 0.99849 / 1.07566 | -0.34692 / 0.08459 / -0.44298 |
| LGB-G | temperature | 1.02209 | 0.62231 | 0.04946 | 0.60442 | 0.99178 / 1.04813 | 0.39856 / 0.00441 / -0.08901 |
| LR | original | 1.10747 | 0.67177 | 0.15281 | 0.93675 | 0.99543 / 1.22190 | 0.11011 / 0.08164 / 0.11928 |
| LR | raw | 1.15477 | 0.65063 | 0.11259 | 0.67431 | 0.98081 / 1.40797 | 0.09106 / 0.09061 / -0.06836 |
| LR | sigmoid | 1.05383 | 0.64275 | 0.12014 | 0.33464 | 1.01294 / 1.09666 | -0.20433 / 0.17169 / -0.01265 |
| LR | temperature | 1.04914 | 0.63599 | 0.07603 | 0.46574 | 1.01807 / 1.07561 | 0.25961 / 0.57461 / 0.08068 |
| RF-G | original | 1.01972 | 0.62098 | 0.05924 | 0.11240 | 0.98650 / 1.04270 | 0.20317 / 0.22164 / -0.17549 |
| RF-G | raw | 1.01473 | 0.61685 | 0.04991 | 0.21042 | 0.97760 / 1.04423 | 0.54952 / 0.46361 / -0.07517 |
| RF-G | sigmoid | 1.03780 | 0.63390 | 0.07722 | 0.30434 | 0.99535 / 1.08282 | -0.32615 / -0.28605 / -0.64448 |
| RF-G | temperature | 1.01517 | 0.61692 | 0.02648 | 0.10861 | 0.98620 / 1.03800 | 0.58232 / 0.63521 / -0.04824 |
| XGB-G | original | 1.02780 | 0.62479 | 0.05439 | 0.60955 | 0.98861 / 1.06315 | 0.44821 / -0.12525 / -0.40021 |
| XGB-G | raw | 1.02933 | 0.62877 | 0.06572 | 0.31696 | 0.99118 / 1.06569 | -0.00803 / -0.14213 / -0.03338 |
| XGB-G | sigmoid | 1.03812 | 0.63375 | 0.07679 | 0.17269 | 0.99899 / 1.07728 | -0.23870 / 0.14695 / -0.49527 |
| XGB-G | temperature | 1.02193 | 0.62302 | 0.04012 | 0.25759 | 0.99407 / 1.04624 | 0.19794 / -0.22386 / -0.00098 |
