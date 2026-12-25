# Phase 7 • Offline supervised dataset architecture

> Phase 8.1 update — The Phase 7 status below is historical. [Experimental authorization](TRAINING_ELIGIBILITY.md) now covers six strict M15 tasks. [Prospective collection](FORWARD_TESTING.md) is active for features only. Deployment remains blocked.

D7.2 is a CPU-only development pipeline for XAUUSD. No training, inference, model selection or order API exists. [Machine Learning Lab](http://127.0.0.1:5173/#lab) projects the last audited strict publication by default.

```
PostgreSQL → scoped repeatable read → confirmed contiguous runs
        ├── Phase 3 trailing arrays → Phase 4 lifecycle snapshots
        │          ↓                       ↓
        │   Phase 5 event playback → Phase 6 close observer
        │                                  ↓
        │           M1, M5, H1, H4 → backward joins at M15 closes
        │                                  ↓
        │                     X7.1 features + source clocks
        └── later paths + frozen ATR and references → Y7.2 targets
                           ↓
        separate immutable segments → audit → publication → lab
                                          └→ optional Parquet
```

## Boundaries

- schema and feature_registry define configuration and feature contracts. price_features vectorizes numerical and UTC transformations. context consumes close observers. multitimeframe_features handles as-of clocks and optional dated sessions.
- eligibility applies provenance and continuity checks. labels can consume frozen references, never feed them back into inputs. datasets orchestrates batches. feature_store owns atomic local files. validation and splits consume development data only.
- GET /api/ml/lab?frame=M15&mode=strict returns registry, progress and a nullable report including five-frame overview, selected quality, outcomes, illustrative folds, gates and archived acquisition counts. Only published aggregates are returned. Unsupported frames or modes fail validation. No request starts a job. The lab loads separately from the trader page.
- The training gate is deliberately closed for this phase. An eligible observation is a candidate for investigation only. No automatic conversion from engineering data to model training is implemented.

## Work and storage

For N bars, W configured windows, K active zones, P patterns, H maximum outcome length and F columns, trailing transforms use O(NW) work for fixed windows. Context adds pairwise zone checks up to O(NK²) plus existing engines and pattern transitions. Pattern lifetime is bounded, though detector prefix copying can be quadratic on long uninterrupted runs. Label evaluation scans up to H future bars per target and inspects ambiguous constituent minutes. M15 joins use binary searches over sorted close times. Pairwise correlation costs O(NF²) on one development frame at a time. The CLI loads source history, retains reduced join indexes, writes one segment at a time and retains per-frame records during audit. Memory is not constant over arbitrary histories.

**Viva — Why use observers?** Final zone and pattern objects contain later lifecycle changes. Recording immutable scalar evidence at each close preserves the historical state and avoids invoking the full dashboard hundreds of times per segment.

See [features](FEATURE_ENGINEERING.md), [labels](TARGET_LABELS.md), [storage](FEATURE_STORE.md), [folds](DATASET_SPLITTING.md), [audit](DATA_LEAKAGE_AUDIT.md) and [readiness](ML_READINESS.md).
