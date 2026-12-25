# Chronological evaluation and prospective protocol

> Phase 8.1 update — The Phase 7 status below is historical. [Experimental authorization](TRAINING_ELIGIBILITY.md) now covers six strict M15 tasks. [Prospective collection](FORWARD_TESTING.md) is active for features only. Deployment remains blocked.

Use walk in backend/app/ml/splits.py with a single sorted target, horizon, frame, configuration, version and mode. Supply eligible observed outcomes only. Reject ties in prediction time, mixed identities, invalid clocks and outcomes overlapping the protected period. Never shuffle.

For validation starting at V, keep a prior row only if its actual outcome time plus embargo seconds is strictly less than V. An outcome exactly on the boundary is purged. For example with V=10:00 and a 15-minute embargo, 09:44 qualifies and 09:45 does not. For expanding history use every earlier row before purging. For rolling history bound the raw prefix to the trailing requested count before purging. Advance by validation block size and keep the short final block visible. This is one-sided walk-forward embargo. No later records enter the history of an earlier fold.

The lab illustrates one-bar direction with initial history floor(N/2), validation size max(1, floor(N/6)) and a one-frame embargo. The strict M15 example has 1,576 resolved eligible rows. Its first fold retains 786, purges two and validates 262. The final two-row remainder has no statistical power. These are engineering checks. No estimators were fitted.

## Prospective test

1. Before any future evaluation, approve a specific label, eligible sources, costs, horizon, acceptance criteria, censoring rules, embargo and minimum calendar and regime coverage.
2. Freeze code and environment hashes, transformations, data manifest and an exact UTC cutoff before the next unseen close. Store that protocol immutably outside Git alongside the private evaluation log.
3. At each subsequent eligible close, record source identity, observed arrival time, gaps, data availability and the read-only snapshot. Freeze it before observing future outcomes. Keep these observations out of development statistics and tuning.
4. Materialize targets separately when each observation window closes. Log outages and unresolved outcomes. Review only at the predeclared endpoint. A change in protocol requires another untouched forward stream.

The July 1 through September 9, 2026 broker-date interval stays excluded under MQ42.1. Because later dates have already informed engineering, the protected sample cannot serve as a newly unseen future period for the present system. The prospective protocol is documented and has not been activated.

Any future imputation, scaling, encoding, feature selection or calibration must fit separately inside each history partition. The lab's whole-development correlations are descriptive only.

**Viva — Why purge by actual outcome?** A barrier may resolve on the second minute or remain open for sixteen bars. Observation overlap follows the actual information interval.
