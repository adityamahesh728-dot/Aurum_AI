# SHAP evidence

Each of eight configurations has three original expanding folds and 210 clocks per fold. All 5,040 model-row explanations have three class outputs. Each record stores UTC prediction time, original inputs (null if missing), transformed values, signed contributions, final outputs and probabilities. Shared per-fold metadata supplies version, column order, expected output, warnings and units. The largest absolute reconstruction error across classes was 1.17 × 10⁻¹⁵. Additivity checks arithmetic. They do not establish attribution precision or forecast validity.

For each class, the Shapley contribution of a feature averages its marginal change across coalitions with permutation weights. Training is strictly earlier than the evaluation block after the label embargo. No evaluation rows serve as background.

- Logistic Regression uses LinearExplainer with all transformed outer training rows. Contributions are logits. A +0.1 shift is not ten percentage points. Apply softmax to the complete vector to recover probabilities.
- Extra Trees and Random Forest use exact tree-path-dependent TreeExplainer with internal training path counts. Outputs are class probabilities. A +0.01 effect adds one percentage point to that output.
- XGBoost, LightGBM, CatBoost and HistGradientBoosting use model-agnostic PermutationExplainer on predict_proba with eight evenly spaced training rows and one antithetic pass, seed 83. These probability explanations are approximate. Tight sums do not remove Monte Carlo or background uncertainty.
- For the shallow pattern forest, pairwise Tree SHAP interactions are stored separately. Fold one's mean absolute bias × quality off-diagonal contribution was about 0.001. Pair interactions are shared between symmetric entries.

Global magnitude averages absolute contributions over clocks and classes. Class-specific positive and negative summaries average the respective half-waves including zeros. A group first sums signed contributions within each row and class, then computes magnitudes. Missingness flags belong to their parent group. Temporal inputs were absent in the frozen models and have no estimated effect. The waterfall combines a feature and its missingness flag. Global transformed-column rankings keep them separate. Absolute Pearson correlations ≥0.85 are recorded on training rows. Correlated or missing inputs can shift the apparent attribution between features.

## Extra Trees G across windows

| Input | Fold 1 | Fold 2 | Fold 3 |
|---|---:|---:|---:|
| Sweep age | .006910 | .005143 | .008084 |
| Support distance / ATR | .002850 | .005482 | .001882 |
| Recent BOS | .000096 | .000217 | .001929 |
| EMA9 distance | .001116 | .001167 | .000697 |

Sweep age had appreciable attribution throughout. Support changed substantially, BOS was concentrated in fold three and EMA9 was small. The leading transformed columns were displacement missingness, range position and sweep-age missingness respectively. Pairwise Spearman rank correlations were about 0.74, 0.54 and 0.63. Repeated use of absence indicators raises a risk that the model recognizes warm-up position. Never infer market causation.

**Viva — Can a negative SHAP value prove a bearish effect?** It decreases a particular class score relative to its baseline. Its meaning depends on the class, units and background.

**Interview — Why aggregate flags with inputs locally?** A median-imputed cell and its flag form one representation of absent evidence. Summing them preserves the waterfall total.

## Mean group magnitudes across folds (LR logits, trees probability)

| Model | Group | Magnitude | Mean positive UP/DOWN/NEUTRAL | Mean negative UP/DOWN/NEUTRAL |
| --- | --- | --- | --- | --- |
| Cat-G | Chart patterns | 0.00108 | 0.00089 / 0.00058 / 0.00015 | -0.00051 / -0.00104 / -0.00007 |
| Cat-G | Liquidity | 0.03350 | 0.01996 / 0.02707 / 0.00323 | -0.02228 / -0.02297 / -0.00501 |
| Cat-G | Market structure | 0.00237 | 0.00092 / 0.00232 / 0.00033 | -0.00207 / -0.00089 / -0.00061 |
| Cat-G | Price action | 0.00885 | 0.00668 / 0.00540 / 0.00119 | -0.00622 / -0.00582 / -0.00123 |
| Cat-G | Support and resistance | 0.00745 | 0.00682 / 0.00368 / 0.00067 | -0.00389 / -0.00596 / -0.00132 |
| Cat-G | Technical | 0.01773 | 0.01921 / 0.00522 / 0.00218 | -0.00537 / -0.01537 / -0.00585 |
| Cat-G | Volatility | 0.00523 | 0.00535 / 0.00146 / 0.00103 | -0.00099 / -0.00626 / -0.00059 |
| Extra-E | Chart patterns | 0.01077 | 0.00678 / 0.00742 / 0.00195 | -0.00691 / -0.00706 / -0.00219 |
| Extra-G | Chart patterns | 0.00144 | 0.00093 / 0.00084 / 0.00040 | -0.00094 / -0.00093 / -0.00029 |
| Extra-G | Liquidity | 0.01793 | 0.00752 / 0.01563 / 0.00374 | -0.01290 / -0.01034 / -0.00365 |
| Extra-G | Market structure | 0.00626 | 0.00283 / 0.00500 / 0.00156 | -0.00302 / -0.00294 / -0.00343 |
| Extra-G | Price action | 0.00728 | 0.00482 / 0.00469 / 0.00140 | -0.00521 / -0.00441 / -0.00130 |
| Extra-G | Support and resistance | 0.00587 | 0.00391 / 0.00283 / 0.00207 | -0.00425 / -0.00331 / -0.00126 |
| Extra-G | Technical | 0.00658 | 0.00400 / 0.00345 / 0.00242 | -0.00506 / -0.00259 / -0.00223 |
| Extra-G | Volatility | 0.00278 | 0.00109 / 0.00192 / 0.00116 | -0.00165 / -0.00194 / -0.00058 |
| Hist-G | Chart patterns | 0.00439 | 0.00307 / 0.00239 / 0.00113 | -0.00175 / -0.00418 / -0.00066 |
| Hist-G | Liquidity | 0.03364 | 0.01648 / 0.02974 / 0.00424 | -0.02211 / -0.01918 / -0.00917 |
| Hist-G | Market structure | 0.00397 | 0.00233 / 0.00282 / 0.00080 | -0.00107 / -0.00039 / -0.00450 |
| Hist-G | Price action | 0.01328 | 0.01090 / 0.00427 / 0.00475 | -0.00476 / -0.00918 / -0.00597 |
| Hist-G | Support and resistance | 0.00893 | 0.00687 / 0.00518 / 0.00134 | -0.00481 / -0.00680 / -0.00178 |
| Hist-G | Technical | 0.01715 | 0.01564 / 0.00621 / 0.00387 | -0.00676 / -0.01123 / -0.00773 |
| Hist-G | Volatility | 0.00467 | 0.00372 / 0.00190 / 0.00138 | -0.00229 / -0.00437 / -0.00035 |
| LGB-G | Chart patterns | 0.00363 | 0.00267 / 0.00187 / 0.00090 | -0.00139 / -0.00352 / -0.00053 |
| LGB-G | Liquidity | 0.02921 | 0.01441 / 0.02580 / 0.00361 | -0.01919 / -0.01604 / -0.00860 |
| LGB-G | Market structure | 0.00344 | 0.00242 / 0.00218 / 0.00055 | -0.00024 / -0.00049 / -0.00442 |
| LGB-G | Price action | 0.01273 | 0.00971 / 0.00473 / 0.00466 | -0.00510 / -0.00753 / -0.00647 |
| LGB-G | Support and resistance | 0.00795 | 0.00596 / 0.00457 / 0.00140 | -0.00442 / -0.00598 / -0.00153 |
| LGB-G | Technical | 0.01571 | 0.01316 / 0.00706 / 0.00334 | -0.00756 / -0.00978 / -0.00622 |
| LGB-G | Volatility | 0.00293 | 0.00218 / 0.00147 / 0.00074 | -0.00158 / -0.00237 / -0.00044 |
| LR | Chart patterns | 0.04942 | 0.01764 / 0.02951 / 0.02698 | -0.02464 / -0.02289 / -0.02661 |
| LR | Liquidity | 0.08720 | 0.02754 / 0.07714 / 0.02613 | -0.05800 / -0.03709 / -0.03571 |
| LR | Market structure | 0.21384 | 0.13261 / 0.13049 / 0.05766 | -0.14361 / -0.10170 / -0.07545 |
| LR | Price action | 0.12275 | 0.05885 / 0.06041 / 0.06487 | -0.05108 / -0.05441 / -0.07864 |
| LR | Support and resistance | 0.13516 | 0.09441 / 0.04579 / 0.06253 | -0.05837 / -0.04330 / -0.10106 |
| LR | Technical | 0.19614 | 0.10064 / 0.07868 / 0.11489 | -0.08834 / -0.13754 / -0.06833 |
| LR | Volatility | 0.09923 | 0.07885 / 0.02193 / 0.04806 | -0.04052 / -0.06169 / -0.04663 |
| RF-G | Chart patterns | 0.00279 | 0.00187 / 0.00183 / 0.00049 | -0.00201 / -0.00173 / -0.00044 |
| RF-G | Liquidity | 0.01884 | 0.00815 / 0.01710 / 0.00301 | -0.01419 / -0.01032 / -0.00375 |
| RF-G | Market structure | 0.00223 | 0.00116 / 0.00181 / 0.00039 | -0.00112 / -0.00132 / -0.00091 |
| RF-G | Price action | 0.01463 | 0.00958 / 0.00946 / 0.00290 | -0.01040 / -0.00879 / -0.00275 |
| RF-G | Support and resistance | 0.00913 | 0.00605 / 0.00531 / 0.00233 | -0.00712 / -0.00502 / -0.00155 |
| RF-G | Technical | 0.01393 | 0.00840 / 0.00906 / 0.00343 | -0.01114 / -0.00589 / -0.00386 |
| RF-G | Volatility | 0.00541 | 0.00313 / 0.00279 / 0.00219 | -0.00305 / -0.00431 / -0.00076 |
| XGB-G | Chart patterns | 0.00354 | 0.00268 / 0.00169 / 0.00094 | -0.00119 / -0.00354 / -0.00058 |
| XGB-G | Liquidity | 0.02524 | 0.01321 / 0.02172 / 0.00292 | -0.01638 / -0.01449 / -0.00699 |
| XGB-G | Market structure | 0.00321 | 0.00256 / 0.00202 / 0.00023 | -0.00019 / -0.00040 / -0.00423 |
| XGB-G | Price action | 0.01081 | 0.00775 / 0.00518 / 0.00328 | -0.00566 / -0.00632 / -0.00423 |
| XGB-G | Support and resistance | 0.00688 | 0.00576 / 0.00345 / 0.00111 | -0.00302 / -0.00589 / -0.00141 |
| XGB-G | Technical | 0.01555 | 0.01376 / 0.00709 / 0.00248 | -0.00670 / -0.00958 / -0.00704 |
| XGB-G | Volatility | 0.00154 | 0.00139 / 0.00069 / 0.00023 | -0.00052 / -0.00136 / -0.00044 |
