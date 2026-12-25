# Phase 4 validation · 22 December 2026

## Historical data audit

AurumHistory reported server first date 2004-06-11, terminal first date 2026-01-02, loaded series start 2026-09-07 12:18, 100,018 series bars and Max bars 100,000. Those are terminal metadata with different scopes. The requested year started 2025-12-22 06:40 and ended 2026-12-22 06:40 exclusive. The terminal log reported unconfirmed coverage for the batch starting 2026-09-03. That batch was not admitted. The configuration limit and loaded series boundary prevent certification of a year of M1 candles.

Fifteen completed batch files passed the native parser and bounds checks. The staging transaction and checkpoint tables recorded 96,825 distinct broker timestamps from 2026-09-10 01:00 to 2026-12-22 06:39 inclusive. A second import added zero. All 27,895 overlapping verified rows matched on OHLC, both volumes and spread, with the known winter mapping used only on the verified side. No staged rows were promoted. The historical range does not imply every minute was present. No unsupported DST rules were inferred.

## Indicator validation

Both studies files contained 120 distinct aligned M1 observations in total after duplicate suppression. No missing database match. The earlier single observation overlapped the batch. The private report is data/reports/native_validation.csv. Price tolerance is 0.005 USD and oscillator tolerance 0.0001. Maximum absolute differences follow.

| Study | Strict maximum | Finding |
|---|---:|---|
| EMA9, EMA20, EMA50 | ≤0.001074 | Within tolerance |
| EMA100 | 0.135794 | Longer research prefix within tolerance |
| EMA200 | 1.702577 | Longer research prefix within tolerance |
| SMA20/50/200 and bands | <0.000001 | Within tolerance |
| RSI, Wilder ADX, DI± | <0.000004 | Within tolerance |
| MACD line | <0.000001 | Within tolerance |
| EMA9 signal | 0.241206 | Different smoothing |
| SMA9 signal | <0.000001 | Within tolerance |
| Wilder ATR14 | 0.366642 | Different smoothing |
| Simple TR mean diagnostic | <0.000001 | Within tolerance |

The application retains its selected MACD smoothing and Wilder ATR. Zone buffers use the application's Wilder ATR. Sample agreement does not validate other periods or alternative brokers.

## Outcome protocol

The window and rules were set before evaluation. There was no tuning against this period. Use post-confirmation independent returns only. Sort by touch close then ID within a frame and method. Keep the earliest interaction and exclude every touch through its next ten bars, even for other zones. This conservative rule sacrifices samples to avoid overlapping windows. Freeze the zone, role, touch close and ATR. Skip formation observations. Require ten subsequent completed bars before resolving any outcome.

Measure from the touch close, positive upward for support and downward for resistance. A one-ATR favorable close before a break attempt resolves a rejection. A close beyond the far edge plus 0.25 frozen ATR followed by another such close resolves a break. If the next close fails that test, resolve a failed break. First resolution wins. No resolution by window end, a pending final-bar breach or inadequate follow-up remains unresolved. These retrospective outcomes differ from the live lifecycle's rolling ATR. An observation after the cutoff is never available to this evaluator.

Rates divide by resolved count only. Zero denominator returns null. The UI shows approximate 95% Wilson intervals using z = 1.96. With x events in n resolved windows, p = x/n and a = z²/n, endpoints are (p + a/2 ± z sqrt((p(1−p)+a/4)/n))/(1+a). Dependence between market observations limits this approximation. Mean favorable and adverse excursion use the greatest positive and opposite intrabar displacement from entry close, floored at zero and normalized by frozen ATR across complete windows. Reaction magnitude is absolute displacement at resolution in ATR. Time is elapsed UTC minutes to resolution. The latter averages use resolved windows only.

## Recorded comparison

Reproduce with GET /api/zones/evaluation?frame=M15&mode=research&as_of=1797914700 and vary frame and mode. The common cutoff is 2026-12-22 04:45 UTC.

| Window | Method | Eligible | Rejected | Broken | Failed | Unresolved | Skipped overlaps |
|---|---|---:|---:|---:|---:|---:|---:|
| Strict M15 | Both individually | 0 | 0 | 0 | 0 | 0 | 0 |
| Strict M1 | DBSCAN | 17 | 3 | 10 | 4 | 0 | 16 |
| Strict M1 | Distance | 17 | 3 | 10 | 4 | 0 | 17 |
| Research M15 | DBSCAN | 74 | 25 | 27 | 13 | 9 | 120 |
| Research M15 | Distance | 76 | 28 | 27 | 12 | 9 | 146 |

Research M15 mean favorable/adverse excursions were 1.850/1.928 ATR for DBSCAN and 1.914/1.741 for distance clustering. Mean absolute resolved reactions were 1.606 and 1.558 ATR. Times averaged 117.46 and 109.48 minutes. Each method selected its own interactions. This comparison cannot establish a superior method or a forecast.

At 04:00 UTC strict M15 displayed M5 support 3608.16–3611.77 and M1 resistance 3614.61–3615.18. At 04:45 UTC the selected close was 3599.39, no eligible support remained below the close, and the nearest M1 resistance was 3604.68–3605.20. These examples are historical. They illustrate cross-frame evidence even when the selected M15 prefix supplies too few reactions for evaluation.

## Verification and viva

The suite exercises pivot delay, plateau ties, zero ATR, cluster splitting, minimum departures, duplicate suppression, bidirectional breaks, role reversal, expiry, confluence, outcome censoring, prefix invariance, historical queries, archives, gap resets, mode separation and unhealthy feeds. Chrome exercised real band selection, frame and mode changes, overlays, historical replay and a 390-pixel viewport. The queried archive is checked against its original result after future bars are appended.

**Why omit unresolved windows from the denominator?** They do not establish an outcome. Treating them as failed reactions would change the measured question.

**Why is research mode separate?** Crossing an unverified gap can change ATR initialization, pivot prominence, clustering and evidence counts. Its results cannot certify a strict history.
