# Phase 8.2 fixed experiment budget

Freeze before scoring. Use 8.1 strict observations, 900-second embargo and three expanding and three trailing-500 folds on sequences 1–18 only. Never rescore sequences 19–22. Run direction 4 first then direction 1, direction 8, long 16 and short 16. Primary metric is mean validation multiclass log loss. Test six algorithms only on compact G. Compare the four fixed 8.1 rules and original D logistic. For primary expanding only use Extra Trees as a prespecified probe of A, B, C structure, D zones, E patterns and F liquidity/displacement. No model selection using these probes. At most 198 outer tree fits and 120 inner boosting pilots. No search or retries with alternate parameters. Use seed 81 and one thread.

Forests use 80 trees, depth 4, minimum 25 rows per leaf and square root feature sampling. Boosters use at most 60 rounds, depth three, up to eight leaves, learning rate .04, L2 3, L1 .1 where supported, minimum 25 observations where supported (XGBoost uses minimum child Hessian 10). Choose iteration among checkpoints 10, 20, 30, 40, 50, 60 by lowest inner tail log loss, stopping after two consecutive checkpoints without improvement. Refit chosen count on outer history. Inner tail is final fifth of training with the same purge and embargo. No random validation. CPU only. A failed library remains explicitly unavailable.

## Implementation notes after execution

A depth of four bounds a binary tree to 16 leaves. Minimum leaf size reduces the influence of isolated observations. Feature subsampling decorrelates trees. L1 penalizes absolute leaf weights and L2 penalizes squared weights. XGBoost child weight is a Hessian threshold, not a row count. Hist and Cat use L2. LightGBM and XGBoost use both. Cat disables bootstrap and random split score noise. Exact parameters and seed are in scripts/trees82.py CONFIG and the registry.

Each pilot fits the maximum 60 rounds on the inner prefix, then reads staged probabilities on the purged tail until patience expires. This is chronological iteration selection, with no compute saving on the pilot itself. Outer refits use the selected count and fresh preprocessing. The 120 selected counts were 71 at 10, 10 at 20, 14 at 30, 7 at 40, 2 at 50 and 16 at 60. The 78 forest fits used 80 trees. The failed serialization attempt duplicated this plan. All six algorithms were available. No parameter search.

**Viva — Why avoid default internal validation?** Some implementations randomly separate validation observations. That can put later labels into the training information set.
