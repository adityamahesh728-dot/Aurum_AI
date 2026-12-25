# Disagreement and selective coverage

The original historical panel contains LR, Extra Trees G, RF G, XGBoost, LightGBM, CatBoost and historical frequency. Each forecast uses earlier eligible features and labels. The models share training data. Votes measure agreement, not independent evidence.

For probability vectors pᵢ, let m be their arithmetic mean. Dispersion is population SD across models by class. Entropy H(m) = −Σ m log m. Jensen–Shannon divergence is H(m) − mean H(pᵢ). Margin is the largest minus second largest component of m. Identical forecasts have zero divergence even when each gives all classes 1/3. In that case entropy is ln(3) and the margin is zero.

The diagnostic requires at least three forecasts. Entropy above 98% of ln(3) gives high uncertainty. Otherwise at least 85% top-class agreement gives strong, at least 65% moderate and the rest conflicting. These are descriptive fixed categories. There were 390 strong, 134 moderate, 106 conflicting, zero high-entropy and zero insufficient panels. Mean vote share was 81.07%, mean entropy 0.9945 nats, mean JS 0.01447 nats, mean margin 0.08763 and mean class SD 0.04929.

## Research abstention

The operational guard withholds by default. Quality, freshness, mandatory inputs, supported regime, in-range features, acceptable spread and validated calibration all require positive evidence. No live model is validated. The following isolated historical sensitivity uses only confidence under reduced-history raw refits. It cannot test live execution, freshness or costs. Each fold computes cutoffs on its internal calibration mean panel, then applies them unchanged to the subsequent outer panel.

| Internal percentile | Kept | Withheld | UP/DOWN/NEUTRAL | Accuracy | Loss | Sequence 95% loss interval |
|---|---:|---:|---|---:|---:|---|
| All |630|0%|257/278/95|47.30%|1.0112|0.971–1.041|
| 25 |435|30.95%|183/193/59|47.36%|0.9931|0.945–1.034|
| 50 |235|62.70%|103/101/31|48.51%|0.9970|0.903–1.076|
| 75 |112|82.22%|52/45/15|47.32%|1.0140|0.856–1.179|

Conditional results have different sample compositions. The fixed sensitivity exercise does not choose a cutoff. At 112 retained rows, accuracy uncertainty spans about 27.5% to 67.6%.

**Viva — Why can consensus fail?** Similar algorithms can reproduce a common historical class bias.

**Interview — What is selective risk?** Mean loss conditional on retaining an observation. Report coverage and class mix alongside it to expose selection effects.
