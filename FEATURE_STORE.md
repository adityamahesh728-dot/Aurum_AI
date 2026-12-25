# D7.2 • Reproducible local storage

Run from the project root using the existing private PostgreSQL configuration. Use one offline writer per mode. The read-only job never invokes the EA or a broker API.

```sh
.venv/bin/python -m scripts.ml_dataset --cutoff 1797956160
.venv/bin/python -m scripts.ml_dataset --audit-only
```

Omit the cutoff to include newly completed canonical bars. The label threshold can be set with --neutral. Use --mode research for an isolated development run with the same conservative source restrictions. The reviewed publication uses strict only.

## Files

PostgreSQL is the canonical candle source. Generated features, labels and checkpoint metadata stay under ignored data/ml/{mode}. Gzip JSONL parts are separate for each contiguous frame segment. Input hashes include the component minutes and intersecting support checkpoints for M15. Code digest covers generation dependencies. Configuration hashes include settings, registry, source policy and session evidence digest. The manifest identifies the dataset version, exact cutoff, frame coverage, source digests and feature/label checksums. Retain any external dated session evidence separately.

A feature key is dataset ID, mode, broker, symbol, frame and prediction close. Source candles are identified by the corresponding open time, segment start, supporting close times and source hash. Missing sparse keys are null. The label key adds target and horizon. Atomic replacement publishes a segment checkpoint after both files, and published.json after successful review. Only consume the manifest identified by published.json. Unpublished partial and superseded trial files may coexist. Never glob all parts together.

On retry the same inputs reuse checked feature parts. The audit verifies label checksums too. Appends rebuild the affected segment and dependent joins, revisiting censored tails. This is segment-level incrementality. Reading the source and audit still scale with history. Progress shows materialization separately from the last audited publication. Audit-only requires a completed materialization. Historical source corrections produce a different identity.

## Parquet

The optional standalone converter uses the pinned open-source runtime in requirements-parquet.txt. An installed local PyArrow 19.0.0 was available on the reviewed Mac.

```sh
/opt/anaconda3/bin/python scripts/ml_parquet.py
```

Alternatively use a Python environment already containing the pinned dependency. Conversion checks publication identity, digests and output row counts. Under the ID directory, features.parquet has typed numeric and nominal fields plus provenance. labels.parquet keeps categorical value and a separate continuous column. Do not use identifiers, availability metadata, quality or outcomes as predictors. No Parquet runtime is required by the live server.

**Viva — Why record code and configuration separately?** Identical thresholds do not guarantee identical calculations across code changes. Either change creates a different materialization.
