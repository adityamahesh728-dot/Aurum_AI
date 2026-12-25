# Phase 8.3 • historical explanation lab

Scope is strict MetaQuotes-Demo XAUUSD M15 four-bar direction, UP/DOWN/NEUTRAL, X7.1 features and Y7.2 labels. This primary task had 630 outer evaluation rows in nine sequences. The other timeframes and targets retain their existing Lab reports. No explanation or forecast is published for live prices. The evaluation folds had been inspected in earlier work. The outer labels were excluded from fitting and calibration within each fold. These results are development evidence. No use of the July–September holdout or model evaluation on the inspected recent partition. Frame-level coverage alone describes the entire pinned development publication.

## Reproduction

Use the existing [8.2 environment](ADVANCED_MODELS.md) and the exact locally produced 8.1 and 8.2 registries. These commands run from the repository root. Only install the additional wheels on a fresh setup. The base environment stays unchanged for capture.

    .venv/bin/python -m pip install --only-binary=:all: --no-deps --target .venv/explain83 -r requirements-explain.txt
    sh scripts/run83.sh -m scripts.attribute83
    sh scripts/run83.sh -m scripts.project83
    sh scripts/run83.sh -m scripts.calibrate83
    sh scripts/run83.sh -m scripts.report83
    sh scripts/run83.sh -m scripts.drift83
    sh scripts/run83.sh -m pytest -q

Run ./start.sh and open http://127.0.0.1:5173/#lab. Choose strict M15. Select a model, fold, UTC clock and class. The waterfall explains the original output. Reliability curves compare separate matched refits. The existing model leaderboard remains below these tools.

The local numerical environment limits thread pools to one. Measured inner job times and process peak RSS were 29.42 seconds and 326.29 MiB for attribution, 16.48 seconds and 258.43 MiB for calibration, and 18.85 seconds and 317.39 MiB for aggregation. These timings exclude interpreter startup. Concurrent jobs share CPU and may use more total RAM. During attribution and calibration the worker logged a completed batch in each interval and heartbeat lag no greater than 1.321 seconds. This short observation cannot guarantee availability.

See [SHAP analysis](SHAP_ANALYSIS.md), [calibration](PROBABILITY_CALIBRATION.md), [stability](MODEL_STABILITY.md), [disagreement](MODEL_DISAGREEMENT.md), [drift](DRIFT_MONITORING.md) and [prospective operations](PROSPECTIVE_RELIABILITY.md).

**Viva — What does an explanation reconstruct?** For class k, output = baseline + sum of signed feature effects. A probability baseline of 0.40 plus effects +0.05 and −0.02 gives 0.43.

**Interview — Why keep original and calibration models separate?** Reserving a calibration tail shortens the training prefix. Comparing a calibrated refit directly to the old artifact would combine that change with the effect of calibration.
