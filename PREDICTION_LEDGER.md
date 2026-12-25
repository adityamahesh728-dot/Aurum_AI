# Append-only PostgreSQL ledger

Alembic 84a001 adds four tables alongside the existing market tables. No original rows or volumes were removed. The frozen protocol describes each model, broker, symbol, horizon, label schema, definitions and software hashes.

- shadow_protocol binds one experiment ID to an immutable JSONB definition and server activation timestamp.
- shadow_panel has primary key (experiment, reference). A successful row contains the original snapshot and a JSONB mapping of six model IDs to immutable forecast records. All records in the panel share issuance time, latency, due time and eligibility. A null reason means eligible. A non-null reason stores a missed or excluded opportunity without probabilities. Prediction ID = SHA-256 of canonical JSON [experiment, reference, model]. Feature and snapshot digests distinguish the raw snapshot from the projected inputs. The protocol supplies shared metadata through the foreign key.
- shadow_result appends one terminal record per forecast panel. Absence of a result is pending. Its separate score mapping stores correctness, assigned probability, log loss and Brier per model. The reference price and direction definition come from the frozen source. Censored, missing and invalid states do not contribute to scores.
- shadow_explanation stores separate checked class contributions for each original forecast. It cannot replace its parent.

Times are epoch seconds UTC. A reference t must lie on the M15 grid after activation. Due = t + 3,600. The database overwrites client issuance and resolution clocks, rejects premature outcomes, late successful inserts and model hash mismatches and enforces probability shape, nonnegativity and normalization. Update, delete and truncate triggers reject changes. The migration refuses destructive downgrade. Treat the database administrator and local code as trusted. Superusers can disable triggers. This ledger is not an externally notarized audit.

The process lock prevents a duplicate local writer. A transaction advisory lock and primary keys protect concurrent retries. On restart, unresolved origins and unseen verified closes are queried again. Missed deadlines only produce exclusions. Closure periods without actual reference bars create no fictional opportunities. Gaps inside a forecast horizon invalidate the target. Corrections after finalization require an independent audit without overwriting the original status.

Run .venv/bin/python -m scripts.test_ledger84 to check a separate transaction-local test schema using synthetic clocks. That test rolls back every fixture. Never direct synthetic observations into real shadow tables. Data, binaries, logs and credentials remain private and ignored.

**Viva — Why one panel instead of separate unrelated model rows?** A crash cannot leave a partial set of models on a timestamp. This keeps comparisons matched and allows a single clock for the entire panel.
