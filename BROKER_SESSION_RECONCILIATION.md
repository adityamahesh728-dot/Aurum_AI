# Session evidence SE17.1 · MetaQuotes-Demo XAUUSD

All dates below are broker wall dates unless marked UTC. The zone is an evidence candidate. No new calendar authorization.

|Effective range|Offset|Session rule or exception|Source|Status and limits|
|---|---|---|---|---|
|2025-12-22 to 2026-03-28|+02 candidate|Midnight or 01:00 starts, December 25 and January 1 absent|MQ42.1 archive audit|Unverified historical schedule|
|March 29 to October 24|+03 candidate|March 27–30 opening shift, April 3 absent|MQ42.1 and Helsinki round trip|Reject skipped hour. No transition-day quote proof. Protected interval excluded.|
|October 25 to November 22|+02 candidate|October 23–26 shift reversed, November 2 opening changed again|DATASET_READINESS.md|Reject ambiguous hour. Clock alone does not explain sessions.|
|November 23 to December 22|+02 under existing policy|November 26 and 27 ended 21:29 and 21:44. Recurrent 01:00 starts.|AurumReference and MQ42.1|Only corroborated rows admitted. Exceptions remain unverified.|
|December 21 diagnostic instants|+02 observed|Weekday trading 00:00–23:00|Four diagnostic TSVs, last 15:40:24 server and 13:40:24 GMT|Computer clock and trading template, no history of quotation hours|
|December 24–25 UTC|No new offset inference|Quote stopped at 23:00:02 on Dec 24. Stored history ends earlier.|Worker heartbeat, PostgreSQL, Phase 16 soak|Stale. No dated Christmas closure authorization.|

The original overlap had fifteen 120-minute breaks and three 3000-minute Friday–Monday intervals plus two Thanksgiving-period exceptions of 210 and 3075 minutes. The wider frozen audit saw 180 dates with 01:00–22:59, 42 with 01:00–23:59 and 15 with 00:00–22:59. Day-of-week templates cannot resolve them. Request a dated MetaQuotes-Demo quotation and trading schedule, independent tick timestamps near Monday opens, Friday closes, transitions and holiday boundaries, and native bars for the same intervals. Other brokers' schedules are not substitutes.

Use scripts.segments17 with optional --start and --stop ISO broker times inside MQ42.1. It intersects half-open ranges with eligible periods before SQL, reads at most seven days per transaction and never reads protected archive bodies. Existing digest metadata authenticates the source list, not every raw byte anew. Full dry run found 27,928 verified overlaps and 247,976 without dated reference corroboration. Nothing new qualified. No data corrections, database migration or promotion occurred. Fresh candidate ranges require their own evidence review and immutable source-to-row manifest before a separate transactional promotion with an audited reversal plan. Do not run the legacy whole-archive audit under this restriction.
