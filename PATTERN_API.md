# Pattern API · P5.1

Local FastAPI under /api/patterns. Use [a historical example](http://127.0.0.1:8000/api/patterns?frame=M1&mode=strict&as_of=1797936600). No broker or AI keys are required.

| GET suffix | Response |
|---|---|
| empty or /all | Focus bars, ranked detections, settings, latest diagnostics, gap evidence, scanner and evaluation |
| /active, /forming, /confirmed, /candlesticks | Active, unconfirmed active, ever-confirmed or candle subsets |
| /details | Full selected item including explanation and cross-frame links |
| /drawing | Selected boundary coordinates with optional fitted curve and pole |
| /quality | Selected score, grade, contributions and normalized maxima |
| /events | Ordered state events, optionally restricted to pattern_id |
| /scanner | Counts, latest eligible close, overdue flag and active identities by timeframe |
| /interpretation | Freshness-gated lead summary |
| /evaluation | Per-name retrospective outcomes and baseline |
| /diagnostics | Per-close failed detector checks, available numerical inputs and settings |
| /archive/{version} | Verified historical snapshot by its 64-hex digest |

The detail, quality and drawing routes require pattern_id from the same frame, cutoff, continuity mode and settings. Use /details for the associated pivots, markers, dynamic limits and invalidation price. Unknown IDs return 404. Use as_of as integer UTC epoch seconds. Omit for current status. Future cutoffs, D1, unknown modes and unsupported horizons return 422. Valid frame values are M1, M5, M15 (default), H1 and H4. Modes are strict (default) and research. Horizon is 5, 10 (default) or 20. Fit tolerance is in (0,1] and buffer in [0,1] in ATR units. The UI offers presets. Empty results are valid. Current explanations require LIVE feed health and a timely selected frame. Numerical history remains available.

POST /api/patterns/archive?frame=M1&as_of=1797936600 explicitly saves a server-generated projection. Use the returned version with the archive GET route. Snapshots use SHA-256 of canonical JSON and a write-once compressed file under the ignored data/patterns directory. Requests never accept arbitrary prices or paths. Archive size grows only on explicit saves. No automatic database migration. Replaying an unarchived cutoff after a database repair or algorithm update can produce a different result.

Configure PATTERN_SETTINGS as a private JSON object and restart. Defaults include point 0.01, tolerance 0.45, flat 0.035, symmetry 0.35, impulse 3, retrace 0.65, curve_fit 0.82, curve_bars 24, duration 80, wait 15, retest 8 and buffer 0.15. Weights follow [the score table](PATTERN_SCORING.md) and must be nonnegative, total 100 and give structure positive weight. Phase 4 settings govern the pivot and zone primitives. The UI explicitly passes its buffer and fit presets.

## Feature schema pattern-1

All features within an item share its UTC available timestamp, equal to the detection close. Fields are pattern, frame, duration in bars, height_atr, width_atr, slopes_atr (upper and lower per bar), error, pivots, atr, rsi, adx, macd, relative_volume, distances by zone role, maturity, regime and confirmed=false. Regime is an ADX strength band below 20, 20–25 exclusive of 25, or at least 25. Missing measures stay null. Optional confirmation_features has its own later available timestamp, confirmed=true, direction and updated quality. Each lifecycle event also carries its own at time.

Current cross-frame links and scores after detection are excluded from the detection vector. No training table, labels or estimator are generated. Any later consumer must join only fields available by its own decision time and preserve mode, broker, version and holdout boundaries.

**Viva — Why include a timestamp even for a pivot?** Time on the chart gives its location. The confirmed field gives the earliest close that established the pivot.

## Phase 6 pagination update

Use offset=0 and limit=32 by default (1–100). Filter with families (comma-separated Candlestick,Continuation,Reversal), phase (All, Active, Confirmed or Developing) and minimum. Pin as_of across pages. Archives contain the returned page. See [validation](STRUCTURE_VALIDATION.md).
