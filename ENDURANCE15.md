# Timed local observations · 24 December 2026

Existing Phase 14 criteria, 10-second fixed slots, no maintenance during sampling. Local evidence in data/ops12/soak-<prefix>*.jsonl. Healthy counts apply all checks. A flagged sample does not necessarily imply a service outage.

|Run|Elapsed / wall s|Healthy / recorded|Missing|Max sample spacing s|SSE events|Reconnects|Max event gap s|Bad messages|Pass|
|---|---|---|---|---|---|---|---|---|---|
|22b18|3599.954 / 3600.009|343 / 360|0|10.675|3353|6|18.737|1|False|
|d50ec|900.005 / 899.989|90 / 90|0|11.033|875|0|4.329|0|True|
|952e05|3600.022 / 3600.003|353 / 360|0|11.048|3482|2|9.416|5|False|

22b18 is the additional prior run, preserved alongside the original Phase 14 failure (three reconnects, 8.23 s). Old process matching could confuse preview or CLI PIDs and old reconnects lack exception details. d50ec and 952e05 are Phase 15. The new hour recorded a TimeoutError in the six-second loopback reader. A distinct unhealthy payload at slot 41 coincided with a healthy operations sample. The sampler runs outside the browser. Neither observation isolates sleep, database, scheduling, network or event loop as the underlying cause.

The server emits connection-specific IDs, a two-second retry and disconnected status on delayed snapshot waits. Recent history loading and OS scheduling can still delay events. Replacement connections refresh canonical bars instead of replaying deltas. Chrome fixture tests covered duplication, disconnect and replacement. Cancellation does not forcibly terminate an in-flight synchronous DB call. Recovery does not establish uninterrupted availability.

Optional dedicated 24-hour run with temporary idle prevention, only when power and collection conditions permit

    caffeinate -i .venv/bin/python -m scripts.soak12 --seconds 86400

No 24-hour claim. New hour flags (overlap possible) and health endpoint states

{'unhealthy SSE payload': 5, 'stream': 2, 'slow': 2} {'HEALTHY': 360}
