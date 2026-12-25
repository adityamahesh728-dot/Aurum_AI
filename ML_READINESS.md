# Machine learning readiness • Q7.1

> Phase 8.1 update — The Phase 7 status below is historical. [Experimental authorization](TRAINING_ELIGIBILITY.md) now covers six strict M15 tasks. [Prospective collection](FORWARD_TESTING.md) is active for features only. Deployment remains blocked.

**Development transformations and label generation are available. Authorized training rows remain zero.** Open [Machine Learning Lab](http://127.0.0.1:5173/#lab) or the local [desktop](data/reports/phase7/lab.png) and [mobile](data/reports/phase7/mobile.png) captures.

## Population

The frozen twelve-month M1 acquisition has 342,953 unique observations across 259 broker dates. Of those, 27,928 matched verified inputs, 315,025 remained research only and zero were quarantined. Protected rows total 67,049 within the research-only group. The other 247,976 research-only rows still lack independent verification. These are prior [reconciliation totals](DATASET_READINESS.md). The job never inspected holdout prices. Independent acquisition, quarantine and research categories apply to M1 only. There are no separate staged higher-frame acquisition counts. Canonical aggregates use eligible M1 only. No protected, synthetic, research-only or quarantined candles entered this build.

The frozen canonical sample spans 2026-11-22 23:00 UTC to 2026-12-22 16:16 UTC, just under one month. It includes later arrivals beyond the acquisition. Never add the two populations. Each frame has 22 contiguous sequences. H4 starts November 23 at 02:00 UTC. Its last close is December 22 at 14:00 UTC. H1 ends at 16:00, M5 and M15 at 16:15. D1 is excluded.

|Frame|Verified / vectors|Runs ≥15|Eligible features|Resolved direction 1|Varying / observed / applicable fields|Missing|Training|
|---|---:|---:|---:|---:|---|---:|---:|
|M1|28,591|22|28,283|28,261|205 / 207 / 210|9.058%|0|
|M5|5,718|22|5,410|5,388|201 / 203 / 206|13.815%|0|
|M15|1,906|22|1,598|1,576|214 / 220 / 236|25.881%|0|
|H1|475|22|167|145|134 / 160 / 206|46.707%|0|
|H4|106|0|0|0|0 / 0 / 206|Undefined|0|
|Total|36,796|88|35,458|35,370|240 candidates across frames|10.792%|0|

Counts across frames overlap in time. Varying means at least two distinct non-null values on core-eligible development rows. It implies no selection or predictive utility. Missingness uses applicable fields and eligible rows only, with 6,659,769 observed out of 7,465,420 cells. H4 raw vectors still contain early price fields. The eligible denominator is zero.

## Eligibility

1. Q7.1 requires canonical closed XAUUSD, scoped broker and source, outside protected bounds. Use contiguous segments only, restarting even at scheduled discontinuities. The research branch keeps these same conservative input restrictions and has its own directory. No unverified staged promotion is allowed.
2. Materialize sparse evidence at every close. Core eligibility requires defined one-bar return, RSI14 and positive ATR14. Fifteen bars is the earliest ordinary initialization. A given downstream target can require additional evidence. No H4 run suffices. No M15 segment initializes EMA100 or EMA200.
3. A labeled observation here means a core-eligible feature row with a resolved one-bar direction. Other targets have independent denominators. Training additionally requires an approved task-specific protocol, suitable coverage and independent prospective testing. These gates remain closed. Missing coverage and the explicit Phase 7 restriction prevent training. The original absence of labels and split machinery has been addressed.

## Quality and outcomes

No nonfinite or out-of-range values were accepted. Near constant means at least 99% of observed values share the mode. Outliers use three interquartile ranges beyond the quartiles. Pearson pairs require 30 common values and absolute correlation ≥0.95. M15 had 29 such pairs and three duplicate pairs including one-bar range position and close location. No columns were dropped. The dashboard shows a selected heatmap. The private report includes all flagged pairs, duplication, missingness, outliers, class shares and regime counts.

M15 had 1,339 uncertain, 68 trending downward, 48 trending upward, 61 high-volatility expansion, 37 low-volatility consolidation, 41 range-bound and four potential-breakout observations. The limited regime sample precludes broad claims.

|M15 horizon|UP|DOWN|NEUTRAL|Censored|
|---|---:|---:|---:|---:|
|1|551|578|447|22|
|4|617|657|236|88|
|8|601|674|147|176|
|16|513|650|83|352|

Across all frames 673,419 label records include multiple targets per timestamp and ineligible warm-up rows. Among eligible M15 rows, long-path outcomes were 423 target first, 883 stop first, 127 timeout and 165 censored. Short-path counts were 375, 846, 172 and 205 respectively. No M15 order remained ambiguous after reconciliation. M1 retained 48 ambiguous long paths and 30 short paths. At 16 bars the positive 1% threshold was reached 231 times, negative 194 times, with separate censoring. These are gross observations only.

## Performance

Single local strict build through 16:16 UTC, low-priority CPU process. Materialization including the source read took 67.776 s, about 543 vectors/s, peak process RSS 286.8 MiB at materialization. Audit and Parquet conversion were separate. Compressed parts used 55,119,440 bytes. Final feature and label Parquet files used 33,471,963 and 3,808,026 bytes respectively. Trial files, indexes and manifests add storage. An extension by one minute replayed 1,106 affected vectors and reused 35,691 in 12.97 s. Returning to the cached cutoff took 5.92 s. Offline operation avoids putting this work on the live request path.

**Viva — Why is one year acquired insufficient?** Most of that year lacks corroboration, and some remains sealed. Eligibility follows verified evidence and chronological continuity.
