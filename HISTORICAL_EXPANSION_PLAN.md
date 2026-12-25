# Historical population and expansion

The local readiness endpoint reported 342,953 unique acquired M1 minutes. Of these, 27,928 verified, 315,025 research-only and zero quarantined. Protected 67,049 is included in research-only, leaving 247,976 nonprotected research minutes. Counts come from aggregate metadata. Protected records were not opened. The 12-month acquisition and the growing canonical store overlap. At 18:18 UTC on 24 December the latter reported 31,353 M1, 6,270 M5, 2,090 M15, 521 H1, 117 H4 and zero D1.

Do not attribute new eligibility to these counts. Publication 89aa5b2b has separate experimental authorization. TRAINING_ELIGIBILITY.md gives M15 direction horizons 1/4/8/16 respectively 1576/1510/1422/1246 eligible examples and long/short 16 respectively 1433/1393. These tasks reuse observations. WALK_FORWARD_VALIDATION.md records direction-4 expanding training 619/829/1039 with 210 validation rows per fold and 1249/261 for the separate recent check. Zero deployment approvals. No additional training or evaluation population inferred from the extra live bars.

## Free evidence collection

1. Retain existing broker timestamps and immutable source manifests. Use AurumDiagnostic on MetaQuotes-Demo to capture simultaneous server and GMT clocks, quote and trade sessions and completed bars across changes. A contemporary offset alone cannot validate last year's DST.
2. Use the existing incremental AurumHistory exporter in separate read-only batches outside the protected interval. Prioritize overlapping verified edges, 00:00 versus 01:00 opens, March and October transitions, then November 26–27 early closes. Collect independently timestamped tick or official broker session records for the exact dates. A second copy of the same CSV cannot establish UTC.
3. Reconcile timestamps, complete OHLC, volumes, spread, session minutes and finality against a second source from the same broker. Require dated evidence before labeling absent holiday intervals. Quarantine conflicts. Keep unresolved bars in staging.
4. Only after explicit review of a new version, compute coverage again with duplicate checks, chronological embargo and unchanged holdout isolation. Keep D1 gated. No paid feed or replacement history.

Updated canonical counts on December 25 at 13:00 UTC were 31,380 M1, 6,276 M5, 2,092 M15, 521 H1, 117 H4 and zero D1. No staging promotion performed.
