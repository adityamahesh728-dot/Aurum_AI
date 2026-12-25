# Prospective feature capture

The private append-only stream started 2026-12-22 17:09:51.445903 UTC. Its first record freezes the dataset ID, source, environment and code digests, policy and cutoff. Run once per machine with the original project environment, without the optional training PYTHONPATH.

    .venv/bin/python -u -m scripts.forward81

Keep PostgreSQL, ingestion and the Mac awake. This independent process uses a file lock and checks the header on restart. A changed environment or protocol requires a separate stream and review. It polls the latest strict completed M15 every five seconds. It logs UTC epoch bar end, ingestion, observation and feature availability clocks, source metadata via the header, X7.1 single-frame features, events, quality and horizon. Append and fsync each record. Late (>120s) and warm-up rows cannot originate a trial. Outages and gaps are recorded, with no reconstruction of missed snapshots. A missing observation breaks pending paths. A late close can still supply realized market information.

At t+4 consecutive closes append the gross direction outcome referencing the immutable origin. For example an eligible 10:00 observation needs 10:15 through 11:00. Missing 10:30 censors the path. No predictions are recorded. Keep these data separate from development. Review coverage after at least 30 sessions and three regimes, require intact clocks, gap accounting and reproducibility before any new approval. A future shadow run requires a fresh protocol, acceptance thresholds, unseen cutoff and one-bar embargo. Collection provides no forecast test and grants no model access.

**Viva — Why record actual availability?** An exchange clock can precede local computation by minutes. Historical availability at close is an idealization.

## Initial operational check through December 23 03:00 UTC

16 records, four eligible, nine late and three in warm-up. Three censored origins and one pending. Nine misses included both delayed database ingestion (up to about 596 seconds from close) and delays between database timestamp and collector arrival (up to about 1,000 seconds). This does not establish the cause of interruptions. Preserve the deadline and exclusions. Check ingestion heartbeats, process scheduling and Mac sleep history before any shadow evaluation. No realized directional outcomes yet.
