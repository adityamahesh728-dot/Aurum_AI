# Local service architecture

```mermaid
flowchart TD
  Finder --> Launcher
  Launcher --> Guardian
  Guardian --> Web[Loopback FastAPI + static React]
  Guardian --> Monitor[Health snapshot and incident log]
  Guardian --> Locks[Check per-service ownership]
  Locks --> Worker[MT5 ingestion]
  Locks --> Collector[Collector and timing observer]
  Locks --> Research[Issuer and review]
  Worker --> PostgreSQL
  PostgreSQL --> Web
  PostgreSQL --> Monitor
  Collector --> Research
  Research --> PostgreSQL
```

scripts/ops12.py serializes launch requests, holds a singleton guardian lock and uses the existing session command registry and process locks. Detached processes are tracked by subprocess handles. The dashboard reuses existing routes for analysis, zones, patterns, structure, strategies, ML, backtests, robustness and assistant. Status polling does not instantiate analytical snapshots per tab. SSE retains its existing shared implementation. The web control file is atomic. Missing workers restart only when their locks are available. Crash retries back off from two seconds to five minutes, resetting after a sustained run. No hangs are forcibly killed. A second supervisor cannot take ownership while the first holds its lock.

Why retain PostgreSQL uniqueness and advisory locks alongside file locks? A file lock limits concurrent writers on this Mac. Database constraints and transaction locks also protect durable identity across crashes. Why keep a process boundary? Rendering and historical analysis can fail or restart while time-sensitive workers remain independent. Why preserve late rows? Excluding downtime after seeing outcomes would bias prospective assessment.
