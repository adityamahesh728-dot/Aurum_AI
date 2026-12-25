# BT10.1 validation · 23 December 2026

**Historical simulation only.** These are exploratory observations from previously examined development history. No independent advantage has been established.

## Frozen audit

Phase 9 parent 8eb8273. Engine snapshot d74eb0a. All three studies shared the following identifiers.

- S9.1 configuration and dependencies SHA-256 2306dcb95fc9ea3c76353279b37c77665605a255f4b8d1a538f9438deda01de4
- Normalized source SHA-256 ea22113887a1f6450e9e978b1d0275a4072045f0b0b8f644bbb2f167deed50be

The original 91 M5 clocks produced 30 hypotheses each. The 13 non-session rules each lost 16 observations per direction to extreme ATR rank. Both session rules lost all 91 per direction. The union is 13 × 2 × 16 + 2 × 2 × 91 = 780. Of 480 high-rank and 364 session flags, 64 overlapped. No missing core, EMA50, ATR or structural initialization losses were observed in that short window. Opposite structure appeared 810 times and regime incompatibility 908 times. Conditions can overlap. The audit CSV lists each rule and direction, including other unsatisfied checks. The 11 matching observations reduced to 10 first confirmations because a block remained active for two closes.

The optimized replay matched status, score, boundary, invalidation, missing checks and risks across all 2,730 reference evaluations. Six further chronological samples per frame matched the original scan, including scenario arithmetic. Future perturbation and cache namespace isolation also passed synthetic tests. This is sampled equivalence, not a proof for every possible market path.

## Study coverage

Database scope at 04:54 UTC began 22 November 2026 23:00 UTC for minute candles. The common study uses 23 November 00:00 through 22 December 21:00 UTC. The one-hour earlier prefix can initialize studies. Later records were excluded. All frames had 22 continuity segments separated by 19 unresolved midnight intervals and two other missing-data intervals. The calendar flagged 1,425 missing active minutes across those gaps including unverified sessions. These are not necessarily lost broker quotes. H1 and H4 reached at most 22 and five consecutive observations. Neither supported complete core initialization. D1 stayed disabled.

| Frame | Closed bars | Core initialized | Core warm-up losses | Missing ATR | Missing EMA50 | Missing structural direction | Directional checks | Runtime seconds |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M15 |1,921|1,199|722|282|1,074|447|57,630|16.18|
| M5 |5,763|5,049|714|274|1,066|402|172,890|26.48|
| M1 |28,815|28,122|693|273|1,029|409|864,450|93.37|

Loss categories overlap. Structural direction and EMA50 are mandatory only where the unchanged rule requires them. Durations use cached analytical segments and include the 25 execution combinations, signed comparisons and statistics through report assembly. Final file serialization is excluded. This is a single local run. The original 539 ms M5 figure measured one full dashboard request. The new batch amortized about 4.6 ms per M5 decision clock. These workloads differ.

## Exit A with reference costs

Independent signed sleeves, maximum eight bars and no added delay. Values are fixed-risk units. Gross here strips costs from the same path. Zero-cost reruns are reported separately.

| Frame | Signals | Entered | Closed | Gross | Net | Mean | PF | Max DD | Non-overlap proxy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| M15 |323|247|227|−12.93|−19.75|−0.087|0.842|35.13|135|
| M5 |770|676|663|+5.82|−27.44|−0.041|0.918|50.46|395|
| M1 |2,182|2,058|2,053|+34.64|−192.11|−0.094|0.822|203.22|1,429|

M15 had 67 overlaps, eight interrupted entries, 20 censored positions and one unresolved final signal. M5 had 91 exclusions, 15 censored observations including two interrupted entries and one unresolved. M1 had 124 exclusions, five censored and one ambiguous among the 2,053 settlements. Its favorable ordering raises the total to −189.11R. No M15 or M5 ambiguity remained for A.

### Strategy coverage

Each cell gives bullish entries / bearish entries, then settled count and net R. Empty cells have no simulated entries. Both session rules stayed gated.

| Strategy | M15 | M5 | M1 |
|---|---:|---:|---:|
|Trend pullback|0/5 · 5 · +5.26|1/9 · 10 · -4.39|28/36 · 64 · -19.06|
|EMA continuation|—|—|2/2 · 4 · -1.18|
|Momentum continuation|10/14 · 20 · +1.89|34/34 · 66 · -8.45|173/185 · 357 · -20.05|
|Breakout and retest|3/7 · 8 · -0.74|13/25 · 37 · -5.86|65/82 · 145 · -24.77|
|Triangle breakout|—|4/7 · 9 · +5.45|15/14 · 29 · -6.04|
|Range breakout|3/8 · 9 · -5.96|16/23 · 39 · -2.18|75/106 · 180 · -30.33|
|Support / resistance rejection|62/80 · 134 · -14.19|119/161 · 276 · -3.30|1/4 · 5 · -0.96|
|Double top / bottom|6/1 · 6 · -0.12|11/11 · 22 · +0.79|41/37 · 78 · -4.41|
|CHoCH and BOS reversal|—|3/4 · 7 · +0.23|10/4 · 13 · -1.39|
|Bollinger reversion|3/0 · 3 · -2.30|10/7 · 17 · +0.31|39/41 · 80 · -1.02|
|Liquidity sweep reversal|1/1 · 2 · +1.59|7/4 · 11 · +0.85|25/22 · 47 · -5.79|
|Fair value gap retracement|21/19 · 37 · -2.57|80/71 · 149 · -11.33|435/449 · 884 · -59.21|
|Order block retracement|1/2 · 3 · -2.61|10/12 · 20 · +0.43|80/87 · 167 · -17.90|
|London breakout|—|—|—|
|New York breakout|—|—|—|

### Subsequent sequences

UTC date of sequence start. Each cell shows settled count and mean R. For rolling and expanding prefix estimates see the saved report.

| Start | M15 | M5 | M1 |
|---|---:|---:|---:|
|2026-11-25|6 · -0.966|28 · -0.006|81 · -0.090|
|2026-11-26|8 · -0.242|27 · +0.199|83 · -0.029|
|2026-11-29|7 · -0.508|29 · +0.142|87 · -0.065|
|2026-11-30|10 · +0.194|37 · -0.013|108 · -0.019|
|2026-12-01|11 · +0.107|33 · +0.240|102 · -0.068|
|2026-12-02|7 · -0.326|22 · +0.010|73 · -0.019|
|2026-12-03|8 · +0.129|28 · +0.514|94 · +0.024|
|2026-12-06|20 · -0.264|29 · -0.475|78 · -0.188|
|2026-12-07|10 · -0.482|29 · -0.262|97 · -0.081|
|2026-12-08|5 · +0.372|22 · -0.377|102 · -0.028|
|2026-12-09|11 · +0.093|39 · +0.106|99 · -0.069|
|2026-12-10|13 · -0.411|38 · -0.058|122 · -0.068|
|2026-12-13|12 · -0.245|32 · -0.097|91 · -0.188|
|2026-12-14|10 · -0.821|25 · -0.451|98 · -0.286|
|2026-12-15|11 · +0.495|45 · +0.028|103 · -0.105|
|2026-12-16|10 · -0.041|26 · +0.291|81 · -0.084|
|2026-12-17|14 · -0.048|40 · +0.020|95 · -0.241|
|2026-12-20|15 · +0.027|29 · -0.352|87 · -0.062|
|2026-12-21|5 · +0.632|23 · -0.126|103 · -0.283|

Positive / negative windows were 8/11 on M15, 9/10 on M5 and 1/18 on M1. Direction also changed across frames. Bullish versus bearish mean R was −0.255 versus +0.034 on M15, +0.064 versus −0.129 on M5 and −0.082 versus −0.104 on M1. The opposite-direction benchmark means were −0.033, −0.096 and −0.102 respectively. Higher alignment did not consistently produce higher expectancy. For example M5 scores 60–69 averaged +0.091R over 166 closes versus −0.227R over 107 at 80–89.

## Sensitivity

| Exit A | Gross rerun | Reference | Spread ×2 | Slippage ×3 | Combined |
|---|---:|---:|---:|---:|---:|
| M15 |−14.02|−19.75|−22.82|−21.11|−24.16|
| M5 |+5.18|−27.44|−39.18|−38.16|−48.83|
| M1 |+28.64|−192.11|−309.59|−255.27|−360.73|

Same-path uniform break-even price costs were −0.5127, 0.0484 and 0.0434 respectively. M5 rejection moved from +12.79R in a free rerun to −3.30R. M1 gap retracements moved from +53.40R to −59.21R. No M1 rule with entries had a positive net total under A.

| Reference net R | A · 2R | B · ATR | C · 1% | D · structure | E · trailing |
|---|---:|---:|---:|---:|---:|
| M15 |−19.75|−15.55|−12.99|−5.63|−26.74|
| M5 |−27.44|−0.02|−27.52|−3.47|+10.01|
| M1 |−192.11|−278.26|−179.74|−101.60|−188.61|

Exit C reached the 1% target on 13/220 M15, 9/647 M5 and 2/2,026 M1 settlements. Bullish / bearish net R respectively was −19.39 / +6.40, +24.96 / −52.48 and −67.30 / −112.44. Exit D is conditional on opposing evidence, so its sample differs substantially.

M5 E produced +10.01R over 674 settlements. Elevated spread changed this to −10.33R, elevated slippage to −2.03R and combined stress to −23.88R. Its bootstrap mean interval was [−0.131, +0.153] R. This is an unstable exploratory observation.

## Sequence bootstrap · central 95% ranges for A

| Frame | Mean R | Win rate | Profit factor | Ending R | Max DD |
|---|---|---|---|---|---|
| M15 |−0.228 to +0.071|31.6–44.3%|0.62–1.14|−52.99 to +16.14|13.65–56.59|
| M5 |−0.145 to +0.063|37.1–46.9%|0.74–1.14|−94.95 to +41.14|21.65–103.83|
| M1 |−0.141 to −0.050|36.7–41.4%|0.75–0.90|−292.83 to −101.70|118.70–298.47|

Only rejection and gap retracement reached the individual M15 resampling threshold. All positive M15 A rule totals involved 20 or fewer settlements. Inspect local uncertainty.json for eligibility per rule. None of the exploratory figures supports production deployment.

## Verification record

452 Python checks passed, including 27 new synthetic and boundary checks. One pre-existing Starlette deprecation warning remains. All 14 browser regressions and the production frontend build passed. Chrome verified equity, drawdown, comparison, ledger drill-down and chart rendering at 1440 and 390 px. The standalone Lab and Phase 9 checks passed. A local background study completed, cancellation was exercised separately and CSV returned HTTP 200. The rolled-back PostgreSQL ledger check passed. No broker orders or protected sample were used.

**Viva — Why retain negative results?** Selecting only favorable exits after comparing many variants misrepresents the original hypothesis and its uncertainty.
