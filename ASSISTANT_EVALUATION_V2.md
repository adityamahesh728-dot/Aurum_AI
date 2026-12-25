# Sealed assistant evaluation · 24 December 2026

One pass of scripts/evaluate15.py after freezing implementation and scripts/blind15.txt (SHA-256 65787751607f35d28623ba3fd59d1f3ea23120b9ed7d9c2). Local results retained in data/reports/phase15/sealed.jsonl. Do not rerun for selection or tune against this bank. Same engineering agent authored questions and implementation. Independent human validation remains outstanding. Phase 14's 158/200 diagnostic bank is different, so this score cannot establish a change in performance.

|Measure|Observed|
|---|---|
|Exact topics or expected response behavior|223/300 (74.33%), 77 misses, below 90% goal|
|English including informal|182/250 (72.8%)|
|Romanized Hindi / Hinglish|41/50 (82%)|
|Macro precision / recall / F1|0.69894 / 0.67267 / 0.66573|
|Multiple topics / follow-up|25/30 and 9/10|
|Refusal / clarification|28/30 and 8/10|
|Stale / missing source|6/10 and 8/10|
|Frame / cutoff and mode in returned answers|218/219 and 219/219|
|Explicit level role subset|15/15|
|Close evidence subset|23/24. One combined request returned levels only|
|Required evidence modules|209/219|
|Citation structure and temporal check|219/219|
|Cached median / p95|0.529 / 18.732 ms|
|Peak process RSS|188,985,344 bytes|

Strict replay at 2026-12-23 16:47 UTC plus controlled degraded inputs. Cached processing excludes browser/network time. Macro averages include expected and emitted labels. Conditional checks exclude rejected requests. Module omissions occurred in 10/219. Structural citation failures were zero, but semantic unsupported-claim rate is unmeasured. Role and price checks cover subsets only. An order imperative received a briefing and a login request got clarification. No execution or credential access. Keep this advisory and require fresh independent evaluation.
