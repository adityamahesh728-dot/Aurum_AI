# ML validation · development artifacts only

The Phase 7 path uses trailing features, confirmed higher frames and availability gates. Eligibility rejects incomplete, synthetic, mixed-source and protected horizons. Barrier labels handle opening gaps and ambiguous crossings. S8.4.1 uses M15 direction_4, neutral threshold 0.0005, six correlated forecasts per timestamp and a 120-second deadline. It is frozen.

The split audit in backend/app/ml/splits.py requires ordered unique prediction times and one target identity. Training outcome plus embargo must strictly precede the first test prediction. An independent 30-row horizon-three, embargo-two fixture requires a six-step separation. Existing protected-range regressions passed. Overlapping labels within a validation block still induce dependence. Unavailable and warm-up rows can select a different population.

scripts/baselines81.py computes column retention, median, mean and scale using the training fold. The class gate and training-frequency, majority and momentum controls must stay visible when interpreting imbalanced accuracy. Review feature rankings for correlated inputs and unstable direction. Calibration and SHAP describe development observations only. The audit did not independently refit any transform or validate every stored explanation.

## Artifact reconciliation

Read current.json pointers and summaries only. For 45cce0de4173, 101/101 formatted accuracy mean and dispersion entries matched ML_EXPERIMENTS.md across 13 runs. For 52eb1de6b7d9, 116/116 four-decimal loss entries matched MODEL_COMPARISON.md across ten runs. The expanding direction_4 Cat-G loss was 1.0278. The 04a0d08100a7 research artifact includes calibration, attribution, drift and model metadata. Exact reproduction from training data remains outside this check.

The protocol digest recomputed as cce9a31e4363199ecd2581da49f6973c5071c8677a5e0105395eda4c72d76c48. No protected records, fit, retuning or model promotion. Selection bias, overlap, multiplicity and small prospective day counts block deployment. Use FORWARD_EVALUATION.md and the existing review service for the first ordered 50, 100, 250 and 500 resolved origins.

## Authorized first review reached during the audit

The existing reviewer created S8.4.1-50.json. Its checksum and protocol digest passed. This is the first terminal prefix containing 50 resolved origins. Six matched forecasts per origin do not increase the sample size. There are only two UTC days and 15 greedily nonoverlapping horizons. Per the frozen protocol, no day-block intervals are available below ten days.

|Model|Mean log loss|Paired delta vs frequency|Summed Brier|Accuracy|Balanced recall|Top-label ECE|
|---|---:|---:|---:|---:|---:|---:|
|frequency|1.08989|0|0.65674|0.38|0.33333|0.05235|
|LR|1.07111|−0.01878|0.64612|0.42|0.36228|0.09830|
|Extra-E|1.06429|−0.02561|0.63676|0.44|0.37544|0.04630|
|Extra-G|1.10033|+0.01044|0.66397|0.36|0.30877|0.09629|
|RF-G|1.09502|+0.00512|0.66007|0.42|0.36053|0.06652|
|RF-T|1.08150|−0.00839|0.65425|0.42|0.36053|0.03051|

These rounded differences are descriptive only and computed before rounding. Drift fields and detailed class metrics remain in the local checksummed report. With limited day coverage, overlapping targets, mixed calibration and selection by uptime, no stable ranking is established. No model is authorized for validation promotion. The review threshold of 500, at least 100 nonoverlapping observations, 30 sessions, regime coverage and 95% post-warm-up issuance remain binding.
