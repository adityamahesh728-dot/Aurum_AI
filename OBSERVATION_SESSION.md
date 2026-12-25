# Observation session on macOS

Use the existing MetaQuotes-Demo terminal, AurumExport23 on XAUUSD M1 with algorithmic trading disabled, Docker Desktop, private local configuration and original project environments. Keep the terminal connected. No new MT5 installation is required. The six-model protocol is already active in this local PostgreSQL database. A source checkout alone has no database, private weights or approval to create a replacement.

## Start and stop

In Terminal 1 from the project folder run the normal app when it is stopped.

    cd ~/Aurum_AI
    ./start.sh

In Terminal 2 choose one supervised session. The default requests temporary idle-sleep prevention while the session runs.

    cd ~/Aurum_AI
    ./observe.sh

For supervision with normal power behavior instead use the following command.

    ./observe.sh --normal-power

From a third terminal check the services.

    cd ~/Aurum_AI
    ./status.sh

Open http://127.0.0.1:5173/#lab and select M15 and Strict. Check the issuer and review worker separately from the optional session supervisor. Use Control-C in Terminal 2 to release its sleep assertion and stop only session-owned children. Processes already running when the session starts remain active. This prevents a session from shutting down the app's worker or a preexisting research writer. To stop independently running issuer and review processes after stopping the supervisor, use the following command. It verifies each project lock and command line before requesting termination.

    .venv/bin/python -m scripts.process84 stop-shadow

Use Control-C in Terminal 1 to stop the normal app's own services. Neither stop command deletes data or changes the activation. To resume use the same startup commands. Never rerun the builder for a running experiment. The supervisor does not activate new protocols.

## Process behavior and failure recovery

Each writer uses its own OS lock. The supervisor checks every five seconds and limits restart attempts to once per 30 seconds per job. It handles SIGTERM and SIGINT, and starts the shadow processes through the isolated CPU environment. The API and frontend have separate lifetimes. If either is down, restore the normal app with ./start.sh. A single supervisor can coexist with the existing application. Do not launch a second competing session.

caffeinate -i -w is tied to the session PID. It uses extra battery power and can generate heat. It does not change permanent settings, override lid closure or guarantee continuous Wi-Fi. When the laptop sleeps or turns off, no forecast is issued. MT5 must resume exports and the database must be available. The ingestion worker drains archived batches, the collector records late arrivals, the issuer scans unrecorded verified closes, and pending outcomes are rechecked. The 120-second cutoff never moves. Network or MT5 interruptions can produce stale exclusions. A missing source bar cannot be counted as a verified opportunity. No prices or forecasts are interpolated. On market reopening, strict feature warm-up restarts after discontinuity.

PostgreSQL pool pre-ping, retries and transactions protect recovery after a connection interruption. A failed transaction may retry only within the original deadline. A sustained protocol mismatch stops issuance. Check the original source and environment before investigating any change. No launch daemon, login task or automatic retraining is configured.

## Observed health

The temporary foreground session reused all five existing locks. macOS showed an idle-sleep assertion and Control-C returned exit code 0. A duplicate issuer was rejected by its lock. The feed remained connected and PostgreSQL and app endpoints were reachable. Sleep logs showed maintenance sleep at 09:32 IST and a full wake at 09:46 IST. The Mac and database clocks differed by about 7 ms in one probe. Absolute network time synchronization remains unverified.

At 2026-12-23 04:33 UTC, the feature-only ledger starting December 22 at 17:09 UTC contained 38 expected verified opportunities, 22 captures, 16 misses, 10 eligible, nine late and three warm-up exclusions. Three outcomes were censored and four pending. Median availability latency was 70.15 s, p95 1,082.62 s and maximum 1,193.54 s. Collector elapsed process time was 11 h 23 min including sleep. The separately monitored observer covered about 57.34% of its measured interval. These clocks do not prove uninterrupted awake service.

For the first post-activation close at 04:30 UTC, export was +0.502 s, ingestion +0.773 s, reader arrival +3.994 s, features +4.117 s and registry issuance +5.728 s. The six explanations were stored at +16.930 s. These are one origin only. Snapshot latency and forecast latency are different measurements.

**Viva — Why retain a missed-opportunity record?** Otherwise a model would be scored only when the system happened to be available, hiding selection bias and operational failures.

## Phase 15 voluntary observation

Open http://127.0.0.1:8120/#health and check issuer, review and power first. Choose Start observation to request temporary idle sleep prevention. Leave the lid open with adequate power. Stop observation releases only the dashboard-owned caffeinate child. Closing a tab leaves this server-owned session active. Server exit releases its assertion. No global settings change.

Alternatively run ./observe.sh in a terminal and stop there with Control-C. A terminal-owned session shows Managed in terminal. Existing sessions have a separate lock and use the process start time if their metadata predates Phase 15. Never stop an existing collection to switch owners. A lock and local origin checks prevent duplicate dashboard sessions. These controls cannot ensure continuous power, connectivity or timely features.

Session counts use stored eligible closed M15 timestamps since start. Ledger counts may lag, missing source bars can suppress the denominator and CLOCK exclusions can explain a residual. Lifetime counts keep previous misses. Sleep intervals come from the last local scripts.reconcile14 audit. Coverage is descriptive, never backfill forecasts. Chrome confirmed a pre-existing terminal session, 33/89 versus lifetime 60/138, 28 late and 26 missed in session. No causal improvement established. Ownership transitions tested with isolated doubles.
