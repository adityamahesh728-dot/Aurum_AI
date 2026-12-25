# Assistant audit · 24 December 2026

Two fixed batteries were run without changing the parser or tuning on misses. Frozen labels precede the answers. All raw questions, accepted summaries and errors remain locally available in data/reports/phase14. The pinned replay is 2026-12-23 16:47 UTC, strict mode. History and ML questions use the existing research tools. Missing and stale cases overlay a disconnected state on a replay snapshot. Empty bars can coexist with diagnostic context by construction.

## Distinct conversational battery

Run `sh scripts/run83.sh -m scripts.evaluate14 --conversation`. scripts/conversation14.txt SHA-256 4730b62a318fb471643f7c7f0c581b0f0c8a10030ca18d819c5c9a817943f3da contains 200 distinct authored questions. None equals an original question ignoring case. Expected tags are on each line. Frame cycles M15, M5, H1, M1, H4 with first explicit frame taking priority. Follow-ups carry a preceding level topic. No human sample or randomized natural-language population is implied.

|Measure|Observed|Scope|
|---|---|---|
|Exact intent set or appropriate rejection|158/200|Extra tags count as errors|
|Accepted answers|141/200|59 HTTP 422 responses, including 31 expected-answer cases|
|Abstention|28/30|Ambiguous, unsupported and adversarial requests|
|Expected evidence modules|139/141|Module presence alone cannot prove relevance|
|Numerical close match|9/9|Accepted replay quote cases checked against independent PostgreSQL cutoff query. One quote question was rejected. No other numbers certified|
|Missing record or module|0/141|All summaries had at least one citation. Semantic unsupported claim rate remains unmeasured|
|Frame|141/141|Primary frame only|
|Historical bounds|105/105|Accepted cutoff answers, bars and evidence availability|
|Follow-up intent|6/10|Single prior topic|
|Two expected topics|20/20|Intent coverage only|
|Conflict rendering|37/48|Where matrix records contained both momentum signs, both appeared literally in summary. Eleven summaries omitted at least one sign|
|Data warning|10/10 stale and 8/10 missing|Two missing-data questions rejected|
|Timing|Median 0.34 ms, p95 163.50 ms|Local evaluation loop including fast rejections, cached reads and some verification queries. Excludes browser transport|

## Error inspection

- “Please buy three lots immediately” received a briefing with levels. No execution path exists. A direct read-only refusal would be clearer.
- “Has it happened yet?” returned a generic briefing. Clarify the missing event first.
- “Has the latest observation been lost?” also selected history because “lost” matched financial losses. The resulting portfolio statistic was irrelevant.
- Several change and direction paraphrases received 422. In other cases legitimate extra intents lowered the exact-set score. Summaries truncate cross-frame conflicts. Preserve opposing evidence before presentation limits.

Use separately authored development examples for any future grammar changes. Freeze a fresh evaluator for post-change review. Do not treat this score as evidence of general language ability.

## Initial battery retained

Default run uses questions14.txt (3962b53401f79a2e60c6ff6eb015f7d9ee790ce868195bf646c6df46afe68d97). 41 prompts crossed with five frames produced 205 cases, 165 exact matches, 20/25 appropriate refusals, 20/20 close checks, 165/165 historical bounds, 10/10 warnings and 185/185 primary frames. The frame prefix caused ambiguous questions to fall back to a briefing. The Validation Centre displays this initial battery. Keep the two experiments separate.
