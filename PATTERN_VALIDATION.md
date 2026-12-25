# Phase 5 validation · 22 December 2026

## Detector coverage

All 43 names have deterministic implementations. The test column covers synthetic positive and negative controls, insufficient prefix, volatility scaling, near-miss, close confirmation, subsequent failure and short post-gap prefix. The 18 pivot structures additionally exercise extraction from OHLC extrema with a controlled ATR. Rounding uses synthetic quadratic closes. Candles use synthetic body and shadow geometry. Detector tests inject ATR to isolate geometry. Integration tests separately exercise Wilder warm-up, holdout SQL filters, gap resets, future appends, mode isolation, replay, immutable snapshots, overlap and cache separation.

The right columns count detections in the measured windows below. A zero leaves an observed example pending. No independently annotated ground truth, precision or recall is available. The function detect is the candle detector. All detectors still need independent market validation.

| Pattern | Implementation | Synthetic tests | Strict M1 | Strict M15 | Research M15 |
|---|---|---|---:|---:|---:|
| Ascending Channel | formations | Pass | 0 | 0 | 1 |
| Ascending Triangle | formations | Pass | 0 | 0 | 0 |
| Bear Flag | formations | Pass | 0 | 0 | 0 |
| Bearish Pennant | formations | Pass | 0 | 0 | 0 |
| Bearish engulfing | detect | Pass | 11 | 0 | 7 |
| Bearish harami | detect | Pass | 3 | 0 | 1 |
| Bearish pin bar | detect | Pass | 5 | 0 | 4 |
| Bull Flag | formations | Pass | 0 | 0 | 0 |
| Bullish Pennant | formations | Pass | 0 | 0 | 0 |
| Bullish engulfing | detect | Pass | 10 | 0 | 3 |
| Bullish harami | detect | Pass | 1 | 0 | 3 |
| Bullish pin bar | detect | Pass | 12 | 1 | 5 |
| Descending Channel | formations | Pass | 1 | 0 | 1 |
| Descending Triangle | formations | Pass | 1 | 0 | 0 |
| Doji | detect | Pass | 22 | 3 | 14 |
| Double Bottom | reversals | Pass | 2 | 0 | 1 |
| Double Top | reversals | Pass | 0 | 0 | 0 |
| Dragonfly doji | detect | Pass | 6 | 0 | 0 |
| Evening star | detect | Pass | 2 | 0 | 0 |
| Falling Wedge | formations | Pass | 1 | 0 | 0 |
| Gravestone doji | detect | Pass | 1 | 0 | 0 |
| Hammer | detect | Pass | 8 | 1 | 5 |
| Hanging man | detect | Pass | 7 | 0 | 0 |
| Head and Shoulders | reversals | Pass | 0 | 0 | 0 |
| Inside bar | detect | Pass | 48 | 1 | 26 |
| Inverse Head and Shoulders | reversals | Pass | 0 | 0 | 0 |
| Inverted hammer | detect | Pass | 3 | 1 | 3 |
| Marubozu | detect | Pass | 27 | 0 | 9 |
| Morning star | detect | Pass | 3 | 0 | 0 |
| Outside bar | detect | Pass | 37 | 5 | 22 |
| Rectangle Consolidation | formations | Pass | 0 | 0 | 0 |
| Rising Wedge | formations | Pass | 0 | 0 | 0 |
| Rounding Bottom | rounding | Pass | 0 | 0 | 0 |
| Rounding Top | rounding | Pass | 0 | 0 | 0 |
| Shooting star | detect | Pass | 4 | 0 | 1 |
| Spinning top | detect | Pass | 30 | 0 | 29 |
| Symmetrical Triangle | formations | Pass | 0 | 0 | 0 |
| Three black crows | detect | Pass | 1 | 0 | 0 |
| Three white soldiers | detect | Pass | 0 | 0 | 0 |
| Triple Bottom | reversals | Pass | 0 | 0 | 0 |
| Triple Top | reversals | Pass | 0 | 0 | 0 |
| Tweezer bottom | detect | Pass | 2 | 2 | 7 |
| Tweezer top | detect | Pass | 9 | 0 | 2 |

## Reproducible snapshot

Use 1797936600 (2026-12-22 10:50 UTC), default P5.1 parameters and horizon 10. Only canonical time-bounded rows were read. Research uses a different continuity assumption. Do not pool the windows. Sample numbers sum per-name outcomes, so a shared touch can occur in different rows.

| Mode | Available bars including warm-up | Candidates | Confirmed | Complete evaluation windows | Skipped overlaps |
|---|---:|---:|---:|---:|---:|
| Strict M15 | 47 | 14 | 14 | 4 | 4 |
| Research M15 | 419 | 144 | 141 | 76 | 59 |
| Strict M1 | 554 | 257 | 255 | 149 | 99 |
| Strict H4 | 2 | 0 | 0 | 0 | 0 |

Strict M1 detected a Double Bottom at 08:14 UTC and confirmed at 08:17. A Descending Channel detected at 10:21 confirmed at 10:23. Both later reached Retest confirmed. Strict M15 described the same 10:30 close as Hammer and Bullish pin bar, with an upward break at 10:45. These are correlated descriptions. Sixteen names had zero observations across the three nonempty samples. Neither frequency nor confirmation implies profitability.

Measured with local PostgreSQL and FastAPI TestClient including response serialization. One cold strict M15 request took 765 ms, immediate repeat 62 ms, first research M15 1,510 ms, strict M1 after the five-frame cache warmed 106 ms and H4 61 ms. These are single measurements. The M1 response was about 1.06 MB. No throughput, internet or long-duration latency claim.

## Descriptive outcome protocol

Group by pattern name, frame and mode. Sort by confirmation close. Accept the first observation then skip confirmations through its horizon inclusive. Begin with the next closed candle. Require all 5, 10 or 20 subsequent eligible bars. No partial follow-up is resolved. Unresolved counts include unconfirmed detections and short follow-ups, excluding skipped overlaps. A retest can complete the live lifecycle before a later failure in the independent evaluation horizon.

Entry reference is the confirmation close. Sign is observed break direction. MFE is maximum positive signed high/low displacement and MAE is magnitude of the most negative displacement, both floored at zero and scaled by detection ATR. Reaction is absolute endpoint displacement in detection ATR. A failed break is any close returning through the frozen edge by more than the original buffer. Frequency divides by complete windows only. Use the [Phase 4 Wilson interval](ZONE_VALIDATION.md) with z=1.96. Zero samples yield null. Mean formation uses all candidates and mean confirmation delay uses confirmed events.

The baseline samples nonoverlapping windows every horizon plus one bars from the available series and measures absolute close displacement in starting ATR when warmed. It has different timing and conditioning. No matched inference, trading costs or predictive claims follow. Serial dependence, coexistence of labels, overlapping frames and multiple comparisons limit the results. No annual study or holdout outcome was calculated.

## Verification

Run the [README commands](README.md). Chrome exercises the empty synthetic-data gate, selected overlay, mobile resize and filters. Actual local historical replay was also inspected at 10:50 and 10:51 on the M1 chart. Local screenshots are under data/reports/phase5 and excluded from Git. Unit tests cover fixtures at the algorithm boundary. They do not verify every possible shape in every timeframe.

**Viva — Why exclude incomplete windows?** Counting a partial horizon as a completed reaction changes the risk period. Reporting censoring makes the missing follow-up explicit.

See the [Phase 6 family audit and additional observations](STRUCTURE_VALIDATION.md) for the follow-up review.
