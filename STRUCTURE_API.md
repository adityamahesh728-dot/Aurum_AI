# Local structure API S6.5

GET /api/structure defaults to overview. Append a section from the table. Example for the fixed review window:

```sh
curl 'http://127.0.0.1:8000/api/structure/events?frame=M1&as_of=1797936600&kind=BOS&limit=5'
```

|Section|Contents|
|---|---|
|overview|Combined chart, evidence, interpretation and page|
|matrix|Closed M1, M5, M15, H1 and eligible H4 aligned at one cutoff|
|events|Newest first, exact kind, offset 0 and limit 40 by default (1–100)|
|details|Pass event_id and the original query context|
|drawing|OHLC open time and end, latest 180 relevant marks, areas and range|
|features|Versioned structure-1 measurements with availability times|
|interpretation|Deterministic evidence summary and conflicts|
|evaluation|Descriptive outcomes at horizon 5, 10 (default) or 20|

Use frame=M15 and mode=strict by default. Research uses the existing scoped continuity exception. Supply as_of in UTC epoch seconds to freeze replay and pagination. Future cutoffs and D1 are rejected. POST /api/structure/archive with historical as_of saves the returned page atomically under data/structure. GET /api/structure/archive/{version} verifies digest and broker. Archive each desired page explicitly. A local digest detects changes but provides no external trust anchor.

Query defaults are sensitivity=2, equal=0.15, buffer=0.15, closes=1, body=1.1, expansion=1.3, fraction=0.65, location=0.8, penetration=0.10, wick=0.20, reclaim=3, lifetime=60, displacement_only=false and block=range (also body or wick).

```
scope → repeatable read → continuity segment → studies + pivots
      → incremental transitions → events → projection or separate evaluation
```

Phase 6.5 replaces the fixed 512-slot initialization boundary. Load the full eligible segment to the last blocking gap and limit the drawing response to 512 rows. See [chronological validation and cache boundaries](MARKET_SNAPSHOT.md). Prior S6.1 event IDs and statistics remain version-specific.

Cache up to 28 results for segments of at most 2,000 bars by broker, mode, frame, settings and exact serialized input. Identical closed inputs can share work across cutoffs. Reproject freshness, matrix and availability for each request. A bounded prefix cache extends copied state for exact appends. Recompute upstream indicators, pivots and context in the eligible segment. For N bars, A active objects, E events and fixed detector windows, transition scans cost O(N × (1+A) + E) excluding upstream scans. Storage scales with N+A+E per snapshot. Greedy baseline search costs up to O(E × N × horizon). Page limits bound serialization, not evaluation work.

Feature values cover structural distances and direction, elapsed break times, sweep side and depth, gap fill and proximity, block proximity, range position, displacement, confluence and conflicts. Use only at availability or later. Missing context must remain missing. Evaluation outcomes are separate.

**Interview — Why key by input content?** Corrections at the same timestamp must invalidate cached calculations.

**Viva — Can an M1 close use an unfinished H1 bar?** No. Every matrix member must already have closed.
