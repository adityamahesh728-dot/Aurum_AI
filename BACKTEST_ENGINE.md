# BT10.1 · Historical simulation

NOT LIVE TRADING. PAST PERFORMANCE DOES NOT GUARANTEE FUTURE RESULTS.

Open [Backtesting Lab](http://127.0.0.1:5173/#backtests) after a fresh ./start.sh. During the existing observation session the separate [preview](http://127.0.0.1:5180/#backtests) avoids any restart. Select a saved study or choose the parameters and run a new simulation. The defaults reproduce the M15 development design. Use CSV for individual observations and JSON for the metrics and configuration.

## Dependency graph

```text
Verified PostgreSQL scope → calendar gaps → independent continuity segments
   → studies + DBSCAN band observer + pattern events + structural observer
   → five clocks merged through each decision close → frozen S9.1 hypotheses
   → chronological first confirmations → delayed opening → hypothetical fills
   → stop / target / time events → one-R ledger → metrics and uncertainty
   → local versioned report → FastAPI → React Lab
```

No connection to order entry, predictor outputs, model fitting or protected rows. Read eligibility uses scope plus the post-protection boundary, terminal provenance and UTC cutoff. Only closes in (start, end] generate observations. Earlier eligible records initialize indicators. The development study ends before shadow activation. The original collector and issuer run independently.

## Engineering boundaries

- freeze.py hashes the S9 source, analytical dependencies, definitions and relevant local configuration. The release stores a separate engine digest, Git HEAD, dataset digest, assumptions and execution timestamp. Reproduction requires matching source data, calendar and software. IDs and elapsed time vary.
- replay.py computes studies once per segment. Observer copies active bands, records only visible pattern lifecycle transitions, and captures structural state after each close. Event time gates confirmations. A single cursor for each frame advances through the selected clock. Only the latest prefix is available for scoring. The level ladder and signed tests reuse Phase 9. An active episode confirms once. Sequence changes reset the episode.
- execution.py maps first confirmations to independent sleeves by strategy and direction. It scans a bounded future path exclusively for settlement. Other decisions never consume future outcomes. A sleeve remains reserved until the exit bar finishes. A capped pool optionally admits highest score then strategy ID, rejects conflicting active directions, and checks the exposure limit. Concurrent sleeves share price paths. Sums across sleeves cannot be interpreted as a funded account return.
- jobs.py uses low priority and a workspace lock for API jobs. Cancel is cooperative at replay and simulation boundaries. A large segment may finish before cancellation takes effect. Atomic compressed per-segment files and complete candidate checkpoints allow resubmission of an interrupted request. Partially completed settlement is recalculated. Disk caches persist locally. No daemon or paid service is required.
- Processing after analytical detection is approximately O(N × 30 + S log S + 25 × S × H × L), with N selected bars, S signals, H holding cap and L lower bars. Detector cost depends on active shapes, clustering and segment length. Memory includes the scoped archive and current segment per frame. Disk scales with distinct source versions. Research bridges can enlarge segments. The full bridged study was not benchmarked.

**Viva — Why use observers?** A pattern's final status can include a later breakout. Replaying dated transitions preserves only information available on each prefix.

[Execution](EXECUTION_SIMULATION.md) · [Costs](TRANSACTION_COSTS.md) · [Exits](EXIT_METHODOLOGIES.md) · [Metrics](PERFORMANCE_METRICS.md) · [Walk-forward](WALK_FORWARD_BACKTESTING.md) · [Monte Carlo](MONTE_CARLO.md) · [Validation](BACKTEST_VALIDATION.md) · [API](BACKTEST_API.md)
