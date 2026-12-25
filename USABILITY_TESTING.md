# Phase 13 verification · 24 December 2026

The original review covered 17 views at 1440 and 390 px. A tall briefing delayed the chart. Repeated navigation, separate strategy requests and dense statistics obscured blockers and uncertainty. Original mobile page heights included 2,397 px for the workspace, 8,348 for health and 9,605 for the lab. Specialist pages remain long.

Local captures are ignored by Git. Compare [desktop before](data/reports/phase13/before/1440-intelligence.png) and [after](data/reports/phase13/after/1440-dark.png), [mobile before](data/reports/phase13/before/390-intelligence.png) and [after](data/reports/phase13/after/390-dark.png). Run `cd frontend && node check-trader.mjs` with the production server running to refresh after images in temporary Chrome profiles.

## Final Chrome pass

Both themes captured at all widths. Initial dark views had zero horizontal overflow. No uncaught page errors. The 360 px toolbar wraps. Desktop and mobile replay both reproduced the 3587.32 close. These are browser viewports, with no physical-device or screen-reader verification.

|Width px|Load event ms|Snapshot ms|First chart frame ms from navigation|SSE receipt to next frame ms|
|---:|---:|---:|---:|---:|
|1440|212|1621|2287|14.4|
|390|53|153|595|5.6|
|360|54|152|565|18.4|
|768|51|182|596|0.3|
|1280|51|261|677|4.9|
|1920|35|163|562|7.2|

One observation per width in order. Cache state and server load confound device comparisons. Canvas presence plus one animation frame is a rendering proxy. The preset change through two frames took 39 ms at 1440 and 37 ms at 390. Responses were 47,011–47,012 bytes. Chrome reported 6.25–6.59 MB used JS heap. Web process RSS sampled separately was 9.84 MB. Neither measures whole-system memory. SSE intervals were 1,010–1,039 ms where two messages arrived. Feed age sampled at 08:55 UTC was 2.32 s and ingestion 0.76 s. Browser timing cannot establish tick-to-pixel latency.

## Human test protocol

Recruit novice and experienced volunteers. Counterbalance desktop and phone order with equivalent unseen replay cutoffs. Prepare expected answers from the eligible source snapshots. Use an isolated stale fixture for feed recognition. Start timing when the chart appears. Without coaching, ask for direction, closest levels, conflicting evidence and freshness. Record accuracy at 10 and 15 seconds, time to first correct answer, misreadings and scrolling. Then time each task below, recording extra clicks, errors and confidence. Repeat by keyboard. Report sample size, median, upper quartile and failure counts separately by experience and device. Human comprehension remains untested.

|Task|Designed path from initial workspace, excluding scrolling and typing|
|---|---|
|Direction, levels, stale state|Read summary, ladder and header directly|
|Active pattern, conflicting frames|Inspect matrix and expand relevant row for detail|
|Blocked rule and study limitations|Compare strategies and expand rule, two clicks|
|Contextual question|Explain rule on expanded row, one more click|
|Save observation|Journal, type interpretation, Save observation, two clicks|
|Replay|Select UTC field, enter time and Apply, two clicks|

## Reliability

The 3,600-second sampler produced 360 samples across 44,676.44 seconds elapsed with a maximum sample gap of 2,119 seconds. Counts were 307 healthy, 29 unknown, 19 degraded and five offline. A dashboard restart during sampling interrupted HTTP checks while the existing SSE connection continued (3,481 events, zero reconnects). A temporary listener restored HTTP and the supervisor subsequently resumed ownership. Stop and restart now check for the Python soak process. Repeat a continuous hour and a separate 24-hour run before claiming endurance. Avoid maintenance during sampling.
