# Local assistant architecture

```mermaid
flowchart LR
  UI[React thread] --> Q[Typed query and finite grammar]
  Q --> T[Fixed tool registry]
  T --> S[Shared closed bar snapshot]
  S --> R[Rule evaluation]
  T --> L[Read only lifecycle ledger]
  T --> H[Pinned studies and aggregate ML health]
  R --> E[Evidence cards]
  L --> E
  H --> E
  E --> V[Extractive summary and clock checks]
  E -. optional explanation ordering .-> O[Loopback Ollama]
  O --> V
  V --> UI
```

The endpoint bounds concurrency to one calculation with two waiting slots. A disconnected browser cancels queued work. A started synchronous computation can finish after the HTTP deadline. Replay caches four immutable prefixes per process. Pinned research reports are cached until restart. Live questions reassemble the snapshot and use the existing structure engine's content cache. One complete retry handles a tick arriving during cold computation. Replay applies a context-local SQLAlchemy before_execute filter to candle selects. Other requests have no cutoff context. Strategy conditions are evaluated once per side from this same snapshot. Stored lifecycle observations are queried separately through read-only SQLite and never written.

### Viva
- Why exclude later studies from replay? Even an accurately computed statistic can leak outcomes unavailable at the decision time.
- Why keep model output so small? Choosing an explanation by ID bounds the output vocabulary and leaves all calculations with deterministic tools.
- Why keep the quote separate? Closed bars feed indicators. A quote can advance while those calculations run.
