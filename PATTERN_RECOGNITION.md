# Pattern Intelligence · P5.1

Open [Patterns](http://127.0.0.1:5173/#patterns) after starting the local stack. M15 strict is the default. Select a scanner frame, filter by family, lifecycle or heuristic quality, then choose one card. The chart focuses on that pattern. Historical selections can be expired. Use Apply cutoff with a UTC minute, then Next bar or Play. Replay advances by nominal timeframe duration and may cross a market closure without revealing another bar. Current resumes the SSE feed.

The dashboard separates observed OHLC, calculated boundaries and interpretation. The gold points identify swings and the detection bar. Dashed segments extend fitted edges through observed times. Arrows mark actual closes beyond a buffer. The red dashed failure level uses the frozen break. Select another timeframe to review conflicting evidence. A historical date uses current database revisions. Save an explicit archive for immutable reproduction.

## Flow and boundaries

1. Use only canonical, closed, real XAUUSD bars by broker and frame. The [readiness policy](DATASET_READINESS.md) excludes the protected period. No staging, native preview, quarantined, synthetic, screenshot or live forming inputs. D1 stays disabled.
2. Reuse the Phase 3 continuity segment. Strict ends at an uncovered scheduled interval. Research can cross only the documented recurring midnight discrepancy. It still reads canonical bars. Wilder ATR14 must be positive. A missing frame can legitimately yield **No eligible pattern detected.**
3. The detector protocol accepts a completed prefix, alternating confirmed pivots and frozen settings. It returns numerical candidates. See [geometry](PATTERN_GEOMETRY.md). The lifecycle and [scoring](PATTERN_SCORING.md) layers add context, events and drawing data. The separate evaluation pass cannot feed detection.
4. An ID hashes version, broker, settings, mode, frame, name, formation open and first detection close. Each qualifying observation emits Candidate and Awaiting confirmation at the same close. The developing list contains those awaiting confirmation. No partially observed pivot is emitted. An already breached buffered boundary at detection is rejected.
5. On each subsequent close project both edges by ordinal slope. Expire crossed lines. A close strictly above the upper edge plus max(one point, 0.15 detection ATR) or below the lower edge minus that buffer confirms. Double, triple, head-and-shoulders and rounding structures invalidate on the opposite direction. Other shapes allow either direction. Record Confirmed and Breakout or Breakdown together. Expire after 15 eligible bars without confirmation.
6. Freeze the broken edge. A close through its opposite buffer fails. A bar intersecting the buffered edge and closing beyond it in the original break direction confirms a retest. Otherwise enter Retest pending and expire after eight follow-up bars. Retest confirmed, Failed breakout, Expired and Invalidated terminate tracking. Historical confirmations remain in the timeline even after failure.

## Scope and duplicates

One first-detection event per name per bar. A five-swing reversal takes precedence over its three-swing suffix. A qualifying pole takes precedence over a channel or symmetrical triangle. Roundings of the same name have a half-window cooldown within each detection block. The latest pivot must have just become available. Different candle descriptions can coexist, such as hammer and bullish pin bar. They are correlated evidence. Neither the UI nor the study treats multiple names as independent votes.

Only one selection is highlighted. Ranking prioritizes active, geometric, confirmed, higher-quality and more recent observations in that order. The scanner reports current active counts and lists per frame. Direction uses an observed break, otherwise the conventional bias. An opposing active observation remains visible even when the same frame also agrees. An overlap requires intersecting formation intervals and overlapping detection-price bands. Nesting additionally requires containment. Cross-frame labels describe the selected cutoff, never an earlier detection feature.

## Runtime and limitations

Each frame uses two consecutive 256-period UTC blocks for first detections. Blocks use the preceding block for warm-up and later eligible closes only for transitions. Up to 768 nominal periods are queried, often fewer after a reset. Ordinal dimensions exclude absent bars. Indicator seeds and Phase 4 zones can differ from full-segment workspaces. The boundary limits long histories and can truncate follow-up around long holidays. Replaying the original cutoff reproduces the visible prefix on unchanged data.

The cache keys include exact bar content, settings, frame, mode and broker. A matching prefix reuses previously extracted candidates and scans only new detection closes. Context, indicators, zone reconstruction and lifecycle projection are recalculated over bounded blocks on a changed prefix. A status or completed-minute change prompts a browser refresh. Tick-by-tick inference is unnecessary.

For N bars, P pivots, K patterns and E zone events, detector fits use constant-size windows. Python prefix copies can cost O(N²). Zone replay can cost O(NP) plus bounded cluster fits. Context lookups cost O(KE), timeline projection O(K times the wait and retest limits), and frame links O(K times active count). Evaluation sorts confirmations and scans at most 20 future bars per accepted window. Memory includes bounded input caches, K event lists and response links. Large M1 responses may exceed 1 MB. No latency service guarantee.

**Viva — Why separate geometry from the lifecycle?** A pivot can describe an earlier bar only after later evidence closes. Separating the two clocks prevents retroactive confirmation.

**What can create false positives?** Low ATR, sparse activity, two-sided volatility spikes and testing many related shapes. Small samples and correlated patterns limit interpretation. No trading recommendation or trained model is involved.
