# Local model registry

The offline runner writes data/ml/experiments81/<digest>.json and atomically updates current.json after a digest round trip. The aggregate contains metadata, publication and source hashes, Phase 7 base checkpoint, model version, seed and parameters. Each run ID covers its settings, splits, metrics and fold models. Identify a fit by run ID, fold index and group. For example runs[0].folds[0].models.D holds the combined first expanding model. Its preprocessing includes observed counts, retained order, medians, flag indices, means and scales. Weight rows and intercepts use the run class order. The API strips fitted parameters and exposes descriptive evidence only.

Trust only artifacts produced on this machine. Use read_checked with the known digest recorded in ML_EXPERIMENTS.md before inspecting JSON. A mutable local pointer is no signature against a malicious writer. Never import downloaded artifacts or pickle. Keep data/ ignored. There is no HTTP training, inference, selection or signal route.

**Viva — Why version the data separately?** Identical code with a later cutoff can produce different class priors, fitted transformations and coefficients.

Phase 8.2 adds a separate [tree artifact registry](ADVANCED_MODELS.md) with a read-only JSON projection. The previous checkpoint and model files remain intact.

## Phase 8.3 registry

Reference checkpoint 7251dc7. The content-addressed reliability report 04a0d08100a767e3449336a9c829b65df93e8ca74a2ca2f182a977c5dc210dbc links private data/ml/research83, explanations83 and calibration83 records. It references the original registries and training fingerprints. Per-fold fits include temperature and sigmoid parameters, pilot decisions, calibration dates, eligibility and probability metrics. A fresh run changes timing-dependent hashes. No existing estimator was overwritten. Only scripts/explain83.py reads the prior tree pickles after checking the pinned report and each payload against its SHA-256. Never substitute an untrusted checkpoint. HTTP endpoints serve JSON only.
