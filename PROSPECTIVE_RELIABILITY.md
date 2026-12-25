# Prospective capture and latency

The feature-only 8.1 stream remains immutable and independently running. Start the application, then run each command once in a separate terminal if absent. The locks prevent duplicate writers. A live process is session-bound. The watcher does not start or repair MT5.

    .venv/bin/python -u -m scripts.forward81
    .venv/bin/python -m scripts.observe82

The observer reads completed stream lines, records only clocks and polls the latest eligible PostgreSQL close every five seconds. It recovers missed timing records by watermark after restart. Incomplete lines wait for completion. The original collector remains the sole feature writer. No missed predictions are generated. The read-only Lab updates observer status every 15 seconds. Caught up means the most recent database close has a snapshot. It does not guarantee continuous coverage.

Clock order is close → export file modification → ingestion timestamp → collector read → available features → stream modification. Deadline = close + 120 seconds. Capture acceptance still uses feature availability. Snapshot modification is a filesystem proxy when within two seconds of availability on the latest row. Earlier writes cannot be reconstructed. Export time uses a unique archived final-minute file mtime consistent with broker wall time and ingestion. Recovery batches or ambiguous matches stay null. The ingestion timestamp precedes commit. Queue time includes database commit, process scheduling, polling and read. Feature time includes input checks. No subtraction is interpreted as pure CPU.

## Evidence through December 23 at 03:15 UTC

17 observations, five eligible, nine late, three warm-up. Two gaps censored three origins and two origins were pending. No predictions. The latest M15 snapshot took 2.735 seconds. Export occurred at +0.869, ingestion +1.331, collector read +2.488 and availability +2.734. No deadline relaxation.

| Stage | n | Median | p95 | Max |
|---|---:|---:|---:|---:|
| Export from close, s |4|0.527|—|1.545|
| Export to ingestion, s |4|0.269|—|0.462|
| Ingestion from close, s |17|118.174|—|596.097|
| Ingestion to read, s |17|2.072|—|999.733|
| Read to available, s |17|0.112|—|0.294|
| Available from close, s |17|295.409|—|1193.543|
| Snapshot from close, s |2|13.496|—|24.256|
| Observer database query, ms |64|10.872|20.051|78.794|
| Observer poll spacing, s |64|5.019|5.031|5.104|

The observer poll sample extends to 03:15:46. Hide p95 below 20 samples. Do not add stage medians from unmatched samples. Short awake-state database probes cannot rule out earlier database stalls.

Mac sleep logs show maintenance sleep and dark wakes, including 08:10–08:30 IST with full wake at 08:31:27. The ingestion log reports 11-row and 10-row catch-up batches at 02:50:11 and 03:00:22 UTC. Their processing took 33 and 17 ms. Sleep interrupted normal scheduling. Upstream availability and collector polling both contributed. These observations do not identify the cause of every missing minute. One ingest worker and one feature collector were present. Database and Mac clocks differed by about 7 ms during one probe. Absolute NTP status required admin privileges and remains unverified. The browser and API are separate from feature capture. No evidence of dashboard saturation was found. No controlled sleep or load stress test was performed.

During the measured 49.76-second comparison run, 25 ingestion heartbeats had median/p95/max lag 1105/1310/1328 ms and one batch took 15 ms. The collector and observer stayed independent. A subsequent application restart loaded the read-only endpoints. Keep the Mac awake on power during planned observation and MT5 connected. Review raw poll gaps in ignored data/ml/latency82 before blaming feature computation.

## Incremental benchmark

Run .venv/bin/python -m scripts.increment82 for the pinned development subset only. The dedicated M15 path bypasses full materialization, target regeneration, unrelated frames and as-of joins. Exact segment keys include input, code, mode and point size. Recompute the changed contiguous segment to preserve initialization. Cache hits check the content digest. Cold 1,572 rows took 1.979 s, then the one-bar extension to 1,573 reused 1,485 and took 0.339 s. All 1,573 single-frame dictionaries matched Phase 7 exactly. These timings omit source queries. This smaller workload cannot be directly compared with the earlier 12.97-second multi-frame run. Historical publications and the frozen live collector were left unchanged.

**Viva — Why avoid backdating missed trials?** A feature observed late could include information unavailable at the intended decision. Rebuilding past predictions would invalidate prospective evidence.

## Phase 8.3 observation session

On macOS start the ordinary app with ./start.sh. For an explicitly supervised session run the following in a foreground terminal.

    ./observe.sh

Stop with **Control-C** in that terminal. The script runs /usr/bin/caffeinate -i for the session lifetime only. It temporarily blocks idle system sleep, can increase battery use, electricity and heat, and does not override lid closure, manual sleep or shutdown. No persistent power settings change. This optional mode has not been activated automatically. The supervisor checks writer locks every five seconds. It starts missing processes and retries a failed child no more often than once per minute. It stops only its own children. After stopping, confirm ordinary services remain active. A changed frozen protocol still requires manual review.

At December 23 03:30 UTC, 34 verified closed M15 opportunities existed after the original 17:09:51 UTC cutoff. 18 were captured (52.94%), 16 missed, six eligible, nine late and three warm-up. Three origins were censored and three pending, with no realized direction yet. Counts use actual canonical closed bars, never theoretical wall-clock minutes. Missing source candles outside the database are unknowable by this measure. Median availability latency 196.34 seconds, maximum 1,193.54 seconds, p95 withheld until 20 samples. Latest latency 1.913 seconds. The 120-second deadline is unchanged.

Feature writer PID elapsed time was 10 h 21 min 19 s when checked. That includes Mac sleep and cannot prove awake uptime. Recorded observer heartbeat coverage was 99.72% for its much shorter monitored interval, counting at most six seconds per consecutive pulse. Historical continuous writer uptime is unknown. The worker and writer locks were active. No retroactive predictions. Keep the 30-session, three-regime review policy.

The stage observer now reads appended complete lines from its latest byte offset, ignores torn tails, resumes from the committed end on restart and avoids database probes until another closed M15 is possible. Cached pulses describe last known closure. Batch ingestion retains five-file transaction cycles with shorter waits while draining a backlog. Feature computation keeps the original causal contiguous segment algorithm and frozen writer unchanged. A separate incremental feature contribution projection reuses unchanged fold artifacts. No new claim of faster live indicator computation.

**Viva — Why count missed opportunities separately from censored paths?** A missed snapshot creates no origin. A later missing close can invalidate an already recorded outcome path.
