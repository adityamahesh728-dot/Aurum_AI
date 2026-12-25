# Interpretation of 8.2 features

A retains the eight price variables from 8.1. B retains eight technical variables. C uses internal direction, recent BOS and CHoCH age. D uses support and resistance ATR distance and score. E uses active pattern count, quality and bias. F uses sweep age, sweep side and displacement. G combines A with RSI, ADX, EMA9 distance, internal direction, recent BOS, both zone distances, pattern count, sweep age and displacement. The 8.1 D logistic comparator keeps its original 26 inputs. Scores compare complete pipelines. The A–F probes isolate groups and do not estimate conditional marginal effects.

Each history retains varying columns with ≥20 observed values. Training medians, missing flags and scaling follow BASELINE_MODELS.md. The registry stores observation counts, exclusions, high correlations (absolute Pearson ≥0.85), native tree importance where available and validation importance. Constant and sparse variables are excluded without examining validation. For missingness see training N minus the observed count. A retained feature can remain redundant in nonlinear combinations.

Rotate each column with its missing flag, or an entire group, by one, two and three quarters of the ordered validation block. Importance is mean rotated loss minus original loss. For example +0.004 means the rotation raised loss by 0.004 nats per row. Rotations preserve local order except at wrap boundaries, but can cross sessions and break correlations. Negative values are possible. Native importances use different scales and training objectives. Do not compare their absolute magnitudes across libraries.

Sweep age led Extra G with mean +0.00442 and SD 0.00909. Support distance and recent BOS each averaged about +0.001. Pattern bias averaged +0.00192 in Extra E, with SD 0.00338. Signs lack stability. Permutation scores are unsigned as to price direction. For directional context the original LR had mean standardized sweep-age logits +0.120 UP, −0.156 DOWN and +0.036 NEUTRAL. This association is model-specific and noncausal.

For later offline explanations, the fold artifact pairs the estimator with preprocessing. The ordered columns, flags, groups, class order, transform and proba functions define the numerical interface. Use only that fold's training rows as background. No SHAP analysis has begun.

**Viva — Why rotate a whole group?** Correlated substitutes can conceal one variable's effect. Joint rotation removes their aligned information together.

## Primary compact mean ± SD of loss changes

| Group or feature | RF | Extra | Hist | XGB | LGB | Cat |
| --- | --- | --- | --- | --- | --- | --- |
| A | -0.00464 ± 0.00477 | -0.00075 ± 0.00421 | -0.00171 ± 0.00603 | 0.00425 ± 0.00511 | 0.00206 ± 0.00644 | 0.00895 ± 0.00963 |
| B | 0.00093 ± 0.00957 | 0.00011 ± 0.00305 | 0.00268 ± 0.00595 | 0.00303 ± 0.00682 | 0.00258 ± 0.00746 | 0.00497 ± 0.00761 |
| C | 0.00017 ± 0.00137 | -0.00332 ± 0.00286 | -0.00093 ± 0.00083 | -0.00246 ± 0.00335 | -0.00168 ± 0.00173 | -0.00023 ± 0.00041 |
| D | 0.00346 ± 0.00155 | -0.00035 ± 0.00184 | -0.00128 ± 0.00308 | -0.00217 ± 0.00478 | -0.00212 ± 0.00483 | -0.00009 ± 0.00185 |
| E | -0.00034 ± 0.00134 | -0.00063 ± 0.00053 | 0.00111 ± 0.00212 | 0.00130 ± 0.00226 | 0.00137 ± 0.00225 | 0.00013 ± 0.00031 |
| F | 0.00198 ± 0.00656 | 0.00234 ± 0.01269 | -0.00274 ± 0.01360 | -0.00299 ± 0.01367 | -0.00193 ± 0.01275 | -0.00101 ± 0.01485 |
| adx | -0.00161 ± 0.00109 | -0.00049 ± 0.00073 | -0.00013 ± 0.00168 | 0.00033 ± 0.00288 | -0.00174 ± 0.00237 | -0.00062 ± 0.00166 |
| body_atr | -0.00024 ± 0.00050 | 0.00007 ± 0.00010 | 0.00043 ± 0.00063 | 0.00026 ± 0.00035 | 0.00037 ± 0.00041 | -0.00025 ± 0.00020 |
| body_ratio | -0.00055 ± 0.00056 | -0.00016 ± 0.00032 | -0.00094 ± 0.00088 | -0.00039 ± 0.00055 | -0.00097 ± 0.00087 | -0.00014 ± 0.00016 |
| displacement | -0.00447 ± 0.00639 | -0.00380 ± 0.00538 | -0.01076 ± 0.02111 | -0.00960 ± 0.01822 | -0.01083 ± 0.02046 | -0.00781 ± 0.01592 |
| ema_distance_9 | -0.00052 ± 0.00338 | 0.00037 ± 0.00072 | 0.00190 ± 0.00452 | 0.00007 ± 0.00283 | 0.00064 ± 0.00408 | 0.00073 ± 0.00205 |
| internal | 0.00014 ± 0.00072 | -0.00415 ± 0.00401 | -0.00045 ± 0.00090 | -0.00204 ± 0.00289 | -0.00118 ± 0.00166 | -0.00023 ± 0.00041 |
| lower_wick | -0.00030 ± 0.00143 | 0.00005 ± 0.00008 | -0.00055 ± 0.00115 | -0.00051 ± 0.00127 | -0.00078 ± 0.00116 | -0.00007 ± 0.00045 |
| pattern_count | -0.00034 ± 0.00134 | -0.00063 ± 0.00053 | 0.00111 ± 0.00212 | 0.00130 ± 0.00226 | 0.00137 ± 0.00225 | 0.00013 ± 0.00031 |
| position_10 | -0.00211 ± 0.00528 | 0.00007 ± 0.00260 | -0.00017 ± 0.00291 | 0.00162 ± 0.00220 | 0.00098 ± 0.00204 | 0.00159 ± 0.00211 |
| recent_bos | 0.00016 ± 0.00093 | 0.00104 ± 0.00162 | -0.00044 ± 0.00061 | -0.00024 ± 0.00022 | -0.00037 ± 0.00043 | 0.00000 ± 0.00000 |
| resistance_atr | 0.00015 ± 0.00107 | -0.00124 ± 0.00072 | -0.00070 ± 0.00010 | -0.00105 ± 0.00111 | -0.00018 ± 0.00058 | 0.00067 ± 0.00122 |
| return_1 | -0.00024 ± 0.00104 | -0.00014 ± 0.00008 | -0.00208 ± 0.00217 | 0.00026 ± 0.00037 | -0.00176 ± 0.00155 | -0.00027 ± 0.00026 |
| return_3 | 0.00037 ± 0.00066 | 0.00011 ± 0.00039 | 0.00001 ± 0.00233 | -0.00052 ± 0.00126 | 0.00004 ± 0.00224 | 0.00148 ± 0.00172 |
| return_sd | -0.00041 ± 0.00193 | -0.00080 ± 0.00397 | 0.00039 ± 0.00425 | 0.00179 ± 0.00276 | 0.00148 ± 0.00389 | 0.00759 ± 0.00916 |
| rsi | 0.00216 ± 0.00572 | 0.00016 ± 0.00246 | 0.00071 ± 0.00479 | 0.00376 ± 0.00729 | 0.00390 ± 0.00829 | 0.00445 ± 0.00494 |
| support_atr | 0.00323 ± 0.00223 | 0.00109 ± 0.00112 | -0.00060 ± 0.00304 | -0.00112 ± 0.00368 | -0.00196 ± 0.00527 | -0.00073 ± 0.00292 |
| sweep_age | 0.00585 ± 0.00442 | 0.00442 ± 0.00909 | 0.00458 ± 0.00178 | 0.00441 ± 0.00232 | 0.00631 ± 0.00077 | 0.00436 ± 0.00492 |
| upper_wick | -0.00017 ± 0.00068 | 0.00019 ± 0.00018 | 0.00042 ± 0.00126 | 0.00156 ± 0.00230 | 0.00186 ± 0.00290 | 0.00052 ± 0.00064 |
