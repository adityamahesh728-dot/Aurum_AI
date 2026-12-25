# Constrained nonlinear classifiers • 8.2

Research only. The primary task predicts gross M15 direction four closes ahead. Secondary tasks use one and eight closes and separate long and short 16-bar first-hit labels. TIMEOUT is a third class. See TARGET_LABELS.md. No observed result authorizes use in trading.

A tree partitions a feature space into terminal leaves. A forest averages class frequencies from those leaves. For example two leaves with UP frequencies 0.25 and 0.45 contribute an average 0.35. Random Forest bootstraps rows inside training and searches split thresholds. Extra Trees randomizes thresholds and uses the full history in each tree. Both capture interactions, but rare leaves can give unstable probabilities. Bagging inside a training partition never changes temporal validation membership.

Boosting adds learning-rate-scaled trees to multiclass scores, F(t+1) = F(t) + η h(t). The softmax maps scores to probabilities. Histogram Gradient Boosting bins numeric inputs, reducing split search cost at the price of resolution. XGBoost regularizes second-order leaf estimates. LightGBM grows leaf-wise and needs a strong depth cap. CatBoost here uses depth-wise numeric splits. Its categorical handling brings little benefit to these numeric groups. A model's family alone cannot establish better forecasting.

## Local reproduction

From project root use Python 3.12 and the existing base environment. Install optional free wheels only in the isolated subdirectory on a fresh setup. This leaves the 8.1 capture environment fingerprint intact. The tested Mac ran x86_64 Python on Apple silicon with an existing OpenMP runtime. No system packages were installed.

    .venv/bin/python -m pip install --only-binary=:all: --target .venv/advanced82 -r requirements-advanced.txt
    sh scripts/run82.sh -m scripts.compare82
    sh scripts/run82.sh -m pytest -q
    cd frontend
    npm run build
    npm test
    node check-lab.mjs

The last command expects the local application running and both frozen registries. Training is offline and single-thread limited. The read-only API never loads the optional libraries or unpickles models. No remote service or paid inference. Run scripts independently from the collector.

## Registry

The 8.1 registry is unchanged. The reference digest begins 45cce0de. The 8.2 registry lives in ignored data/ml/experiments82. The measured report digest is 52eb1de6b7d93669c67d554e265c5d314a1be07386631c7b55ce684aa69e7d1c. Each report binds code, base checkpoint 62353f8, pinned manifest, model versions and settings to fold clocks, training ranges, inner decisions, performance, permutation results, resources and artifact hashes. Timings change across executions. Compare fold clocks, parameters and predictions or scores for reproduction, not time-varying report IDs.

198 outer fold models were stored with training-only transformations. All referenced artifact hashes were checked. Their summed sizes were 16,159,805 bytes. Hashes check integrity against a trusted reference. Pickle can execute code. Never deserialize untrusted files. No loader is exposed. The first full attempt failed during JSON encoding of float32 scores. We repeated the identical plan after casting probabilities to double. Unreferenced private files from that attempt remain outside Git. No tuning or configuration changes followed the failure. Synthetic smoke tests are excluded from results.

**Viva — Why keep two registries?** The old fitted controls define a reproducible comparator. Replacing them would obscure whether the methodology or the model changed.
