# Fixed continuity protocol 14.1

Freeze before sampling. Use 900, 3600 or 86400 seconds, with ten-second slots starting at zero and ending before the deadline. Expected counts are 90, 360 and 8640. Retain every JSONL, including incomplete logs. An absent summary never passes. Launch and stop share an exclusive nonblocking file lock with the sampler.

Require every slot, start lateness at most two seconds, HTTP GET / and /api/ops success within five seconds combined, healthy supervisor, PostgreSQL and LIVE feed, known stable supervised web, collector, issuer, review, worker and guardian PIDs. Require zero reconnects, no unhealthy M1 stream payload, maximum five seconds between SSE events including endpoints, absolute database clock skew and elapsed monotonic versus UTC divergence at most two seconds. Both final elapsed durations must be within two seconds of target. Scheduled market closure can fail the LIVE criterion even with healthy infrastructure. Separate service availability from data freshness when interpreting failures.

Use recorded healthy / expected. Missing slots stay in the denominator. Compare missing slots with pmset Sleep and Wake intervals using scripts.reconcile14.sleep_windows. A clock divergence alone cannot identify sleep. Supervisor data can be cached for up to 50 seconds. Rapid failures between samples can escape detection. Use bar_id (symbol, frame and UTC opening second), feed close time, ingestion delay, tick and SSE receipt time to align records. No bid/ask values are persisted by this sampler.

From the project root with the supervised stack running, AC power and lid open, run `caffeinate -i .venv/bin/python -m scripts.soak12 --seconds 86400`. Keep the terminal open. No automatic service restarts or configuration changes are requested by this command.

The nonblocking lock probe during the smoke test raised BlockingIOError as intended. The probe did not issue a stop command. The 15-minute smoke run included ordinary read-only analysis and browser tracing. The following one-hour run is separate and uses the same predeclared criteria.

## 24 December 2026 observations

The 900-second smoke run (soak-4e63946208a2480ca4cfd40f5a54c593.jsonl) passed with 90/90 healthy samples, zero missing, 876 events, zero reconnects, maximum gap 1.241 s, monotonic duration 899.999 s and wall duration 900.011 s.

The separate one-hour run (soak-22b18c93a9e24657bc6706932d2ed655.jsonl) began at 12:04:14 UTC. Its continuity criterion failed before completion. At 260 of 360 slots recorded, 257 were healthy. Three SSE reconnects and a maximum gap of 8.228 seconds exceeded the predeclared limits. One HTTP observation near 12:30:05 UTC took 6.70 s and reported OFFLINE. Missing health fields at that time cannot establish a PostgreSQL outage. The supervisor subsequently reported HEALTHY. The full duration and final counts were pending at checkpoint. Use the final summary line when available. An incomplete file cannot pass.
