# S8.4.1 · first authorized review

Checksum verified against the stored aggregate S8.4.1-50.json. Only the first 50 resolved timestamps are scored. Six entries per timestamp give 300 forecasts. Only 15 greedy non-overlapping horizons and two UTC days are represented. Independence of even these 15 is unproven. Observed classes in matrix order are UP 20, DOWN 19, NEUTRAL 11. Rows are actual classes, columns predicted.

|Entry|Accuracy|Balanced|Macro F1|Log loss|Δ loss vs frequency|Brier|Top-label ECE|Confusion|
|---|---|---|---|---|---|---|---|---|
|Extra-E|0.44000|0.37544|0.32927|1.06429|-0.02561|0.63676|0.04630|[[12, 8, 0], [9, 10, 0], [7, 4, 0]]|
|Extra-G|0.36000|0.30877|0.27003|1.10033|0.01044|0.66397|0.09629|[[8, 12, 0], [9, 10, 0], [8, 3, 0]]|
|LR|0.42000|0.36228|0.30617|1.07111|-0.01878|0.64612|0.09830|[[7, 13, 0], [5, 14, 0], [3, 8, 0]]|
|RF-G|0.42000|0.36053|0.31414|1.09502|0.00512|0.66007|0.06652|[[9, 11, 0], [7, 12, 0], [8, 3, 0]]|
|RF-T|0.42000|0.36053|0.31414|1.08150|-0.00839|0.65425|0.03051|[[9, 11, 0], [7, 12, 0], [8, 3, 0]]|
|frequency|0.38000|0.33333|0.18357|1.08989|0.00000|0.65674|0.05235|[[0, 20, 0], [0, 19, 0], [0, 11, 0]]|

Extra-E led accuracy (22 correct versus 19 for historical frequency), balanced recall and macro F1. It also minimized loss and Brier. Its paired loss was 0.02561 lower. LR and RF-T also beat frequency on loss. RF-G had better accuracy but worse loss, illustrating the penalty for confident errors. RF-T had the smallest calibration error. The aggregate contains no additional baseline or separately scored non-overlap subset. Small bins make calibration comparisons fragile.

|Entry|Per-class precision|Recall|Occupied bins [count, confidence, accuracy]|
|---|---|---|---|
|Extra-E|[0.4286, 0.4545, 0.0]|[0.6, 0.5263, 0.0]|[[48, 0.4453, 0.4167], [2, 0.5302, 1.0]]|
|Extra-G|[0.32, 0.4, 0.0]|[0.4, 0.5263, 0.0]|[[50, 0.4563, 0.36]]|
|LR|[0.4667, 0.4, 0.0]|[0.35, 0.7368, 0.0]|[[26, 0.4645, 0.3462], [23, 0.5409, 0.4783], [1, 0.6032, 1.0]]|
|RF-G|[0.375, 0.4615, 0.0]|[0.45, 0.6316, 0.0]|[[47, 0.4663, 0.4043], [3, 0.5295, 0.6667]]|
|RF-T|[0.375, 0.4615, 0.0]|[0.45, 0.6316, 0.0]|[[49, 0.4492, 0.4286], [1, 0.5138, 0.0]]|
|frequency|[0.0, 0.38, 0.0]|[0.0, 1.0, 0.0]|[[50, 0.4323, 0.38]]|

No defensible predictive advantage yet. Overlapping labels, sleep-related selection and missed windows can bias even the direction of the differences. The preregistered 2,000 paired UTC-day resamples require ten days, so intervals are unavailable. See PROSPECTIVE_EXPERIMENT.md. Next review at 100 resolved origins after earlier origins are terminal, then 250 and 500. Only an explicit review after 500, ≥100 non-overlapping, ≥30 sessions, three regimes with ≥30 each, ≥95% on-time coverage after warm-up, leakage checks, consistent block improvement, acceptable calibration and Brier can consider candidacy. Separate cost-aware strategy evidence is required. No promotion or use of later outcomes.
