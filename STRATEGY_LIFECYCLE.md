# Observation lifecycle

A scan evaluates both hypotheses at one cutoff. Missing core inputs give Unavailable. Other quality failures give Data quality blocked. Incompatible market identifies opposition. Monitoring waits for geometry, Developing has the first geometry check, Awaiting confirmation has all geometry, and Conditions satisfied requires every mandatory check. Failed retests may be Invalidated immediately.

Record observation appends a 30-row panel to data/strategies.sqlite. Each stream separates version, broker, timeframe, mode and replay/current. A SQLite immediate transaction serializes inserts. The composite key rejects duplicate clocks, equal fingerprints are idempotent and conflicting or reverse writes return 409. Update and delete triggers protect normal application use. A local administrator can still replace the file.

First detection starts at the first recorded active close. The next observation checks the previously recorded adverse boundary and eight-interval expiry before confirmation. Confirmation locks the scenario. A different linked event starts a separate episode. Repeated satisfaction within an episode retains its confirmation and setup ID. An interruption, incompatible state or lost geometry can end continuity. Later requalification can start another episode. Group IDs help identify related hypotheses. Expired and Invalidated records retain their clocks.

The page distinguishes snapshot matches from the timeline of explicitly saved observations. The timeline is sparse. Skipped intervals cannot establish a continuous path or intrabar touch order. Replay does not reconstruct actual historical issuance. No background service records strategy events.

**Viva — Why two clocks?** The candle close establishes market time. The ledger clock records when this reconstruction became available locally.
