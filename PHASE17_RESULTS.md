# Phase 17 · 25 December 2026

Baseline f282cca. No broker export installed, new acquisition, promotion, training, holdout inspection, trade, or remote publishing. Existing local dependencies only. No new paid service.

- [Coverage](HISTORICAL_INVENTORY.md) matches the final Phase 16 canonical snapshot. [Segment evidence](BROKER_SESSION_RECONCILIATION.md) leaves 247,976 nonprotected research minutes without corroboration.
- [Acquisition](HISTORICAL_ACQUISITION.md) covers the uncompiled terminal script and bounded [dry run](HISTORICAL_DATA_QUALITY.md). No files were found in history17. Five-year availability remains unknown.
- [Native verification](MULTITIMEFRAME_RECONCILIATION.md) matched all comparable windows. H1 and H4 retain partial exclusions, D1 remains blocked.
- [Outcome audit](MISSING_OUTCOME_AUDIT.md) found no authorized recovery. Operational counts remain 66/146 issued, 57 resolved, 9 missing, no pending. Session 39/97. Below the 100-origin review gate. No interim model comparison.
- [Sufficiency](ML_DATA_SUFFICIENCY.md) includes descriptive observed labels on other frames, with zero training authorization outside the six M15 tasks. Existing direction-4 expanding training counts are 619/829/1039, evaluation 210 per fold and separate recent 1249/261. 1314 of 1510 regime tags are uncertain. See [proposed methodology](PREDICTIVE_RESEARCH_PROTOCOL.md).
- [Features](FEATURE_QUALITY_AUDIT.md) found 21 absent and seven constant fields, seven additional ≥99% near constants, one exact varying duplicate and 19 highly correlated pairs. Review pattern maturity drift with missingness before interpreting it. No frozen columns changed.
- Application ready, database healthy, terminal heartbeat observed, last quote December 24 23:00:02 UTC, last completed M1 through 18:45 UTC. Session unverified. Transport checks for both December 25 windows passed their gap and reconnect checks. Both original LIVE results remain failed. Fresh active-market tests pending eligible quotations.

## Reproduction

Run from the repository root using the existing environment. Inventory and sufficiency regenerate the corresponding Markdown reports. Segment audit prints per-week evidence. No schema migration is required.

    sh scripts/run83.sh -m scripts.inventory17
    sh scripts/run83.sh -m scripts.segments17
    sh scripts/run83.sh -m scripts.sufficiency17
    .venv/bin/python -m scripts.health17
    .venv/bin/python -m scripts.stage17

Measured elapsed seconds and peak process RSS on this Mac were 6.14 s / 61,755,392 bytes for inventory, 11.24 s / 68,362,240 bytes for nonprotected segments and 15.47 s / 222,343,168 bytes for publication statistics. Single runs, no five-year throughput extrapolation. The publication script reads one frozen compressed segment at a time and retains label timing pairs for this bounded publication. Partition future long histories by month and carry open horizon state before reusing this design at scale. The native archive comparator uses a single reference stream and weekly indexed transactions. The CLI uses a maximum 12 new batches per default invocation.

Tests passed 718 backend and 22 Playwright, one frozen numerical xfail and one existing TestClient deprecation. PostgreSQL synthetic ledger rolled back, isolated production build passed, fingerprint cce9a31e4363199ecd2581da49f6973c5071c8677a5e0105395eda4c72d76c48 unchanged. MT5 manual export and active-market continuity remain unverified.
