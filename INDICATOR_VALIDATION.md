# Phase 3 validation record

## Independent numerical checks

Run `.venv/bin/python -m pytest -q` and then `cd frontend && npm run build && npm test`. The integration suite also accepts an isolated, migrated PostgreSQL schema via AURUM_TEST_URL. Never point tests at the market database. Test prices in backend/tests/test_analysis.py are fictional.

- On a unit ramp each seeded n-bar EMA and SMA equals the last close minus (n−1)/2. Each slope is one. A descending ramp flips the sign. The EMA12 and EMA26 lag difference is seven. A constant line difference makes the MACD histogram approach zero.
- With high and low one unit either side of this ramp, TR and ATR are two. Directional movement is one on one side only, yielding DI 50 and 0, ADX 100 and RSI 100 or 0. The active Supertrend line is six units from midpoint after the trend is established.
- Independent Python statistics and scalar loops check population bands, realized sample deviation, ROC, stochastic RSI, tick activity and rank extremes. Flat prices, zero activity, extreme moves and insufficient prefixes exercise null handling.
- A 241-bar prefix is compared to the first 241 outputs of a 320-bar run. Events are filtered by their confirmation times. The test requires exact equality and unique occurrence IDs. Separate controlled pivots test both RSI divergence types, Fibonacci timing and midpoint.
- Isolated database tests check the instant before and at the first M15 close, synthetic exclusion, missing M1, backfill invalidation, historical stability, D1 rejection and withheld current prose. Browser regressions include an empty broker history with synthetic fixtures present.

## Real MetaQuotes-Demo evidence

At 2026-12-21 14:45 UTC, the latest M15 close was 3627.84. Calculated RSI14 was 35.619, ADX14 was 25.990, MACD was −6.238 and ATR14 was 7.482. M15 had 63 uninterrupted bars. ATR rank had initialized, while width rank still required six additional closes. The resulting regime was Uncertain. Direction and strength remained available. H4 had three uninterrupted bars after the schedule reset, despite 101 stored eligible H4 bars.

Chrome displayed the real matrix, enabled overlays, switched frames, advanced the M1 close from 14:45 to 14:46 and honored a historical 14:30 cutoff. At 390 pixels the body width was 390. One local run took 1,006 ms from navigation to a visible chart canvas. This is a smoke measurement on this machine.

Two reference batches produced identical counts. After migrations 24a001 and 30a001 all overlapping OHLC, volumes and spreads matched on 5,434 M5, 1,811 M15, 451 H1 and 101 H4 records per batch. Two native H1 periods and 23 H4 periods lacked eligible stored counterparts. Native candle parity does not prove indicator parity.

## Optional MT5 buffer comparison

The read-only AurumStudies source compiled with zero errors and warnings. No native indicator snapshot was available during initial verification. Keep the EA attached, refresh Scripts and run AurumStudies on MetaQuotes-Demo XAUUSD M1 with algorithmic trading disabled. Use the actual output path in `.venv/bin/python -m scripts.compare_studies "/path/to/studies_EPOCH.csv"`. The script rejects mismatched time or closing price and reports AURUM minus terminal values for each available field. Null means unavailable.

Recursive studies can differ when the terminal has a longer prefix or different seeds. AURUM intentionally resets after unresolved gaps. The [MT5 MACD specification](https://www.metatrader5.com/en/terminal/help/indicators/oscillators/macd) uses a simple signal average, while this engine uses EMA9. The ADX reference requests [iADXWilder](https://www.mql5.com/en/docs/indicators/iadxwilder). Inspect actual residuals before attributing differences to smoothing. The script does not cover custom studies such as Supertrend.

## Phase 3.1 native evidence

The initial studies file for the M1 close at 04:27 UTC on 22 December 2026 yielded one aligned observation. In strict mode EMA100 and EMA200 exceeded the price tolerance. Both came within tolerance in research mode with the longer prefix. The EMA9 signal and Wilder ATR differed in both modes. SMA9 signal and the simple true-range diagnostic matched this point. These are point checks only. [Procedure and interpretation](PHASE_3_1.md).

## Phase 4 update

The extended capture expanded the comparison to 120 distinct matched completed M1 observations. See [results](ZONE_VALIDATION.md). EMA100/200 initialization differences remained in strict mode. The simple signal average and simple true-range diagnostic agreed within tolerance. No indicator defaults changed.

## Phase 14 · independent reference matrix

Run `sh scripts/run83.sh -m pytest backend/tests/test_independent14.py -q`. The scalar oracle uses Python statistics, adjacent differences and recurrence relations. It never calls the production smoothing or ratio functions. Test all 275 positions of a deterministic oscillating synthetic series with a one-bar shock at index 151. Require absolute error ≤ 1e-7, zero relative tolerance, matching missing values and the same output columns. Recompute prefixes at 14, 33, 150, 199 and 201 bars and compare exactly. Both signal variants passed. This checks recomputation, with no claim of separate stateful streaming parity.

|Outputs|First possible bar (one based)|Reference|Result|
|---|---|---|---|
|EMA 9,20,50,100,200 and slopes|n, n+1|Arithmetic seed, 2/(n+1), first difference|Pass|
|SMA 20,50,200|n|Window mean|Pass|
|RSI 14|15|Wilder gain/loss|Pass|
|Stochastic RSI K,D|30,32|14-value range, two 3-value means|Pass|
|ROC|13|12-bar percent return|Pass|
|MACD, signal, histogram|26,34,34|12 minus 26, nine-bar EMA or SMA|Pass|
|ATR, normalized ATR|14|True range includes first high-low, Wilder, percent close|Pass|
|Supertrend|10|10-bar Wilder range, 3x bands and direction switches|Pass|
|+DI, −DI, ADX|15,15,28|Dominant directional move, exclude first TR for DI, smooth DX|Pass|
|Bands, bandwidth, percent B|20|Population deviation, two sigmas|Pass|
|Realized volatility|21|Sample deviation of 20 log changes times 100|Pass|
|ATR, realized and width ranks|63,70,69|50-bar midrank scaled to 0–100|Pass|
|Volume means, relative activity, spike|20/50,21,21|Tick count versus prior 20, threshold 2|Pass|
|VWAP|Unavailable|Placeholder only|Insufficient evidence|
|Fibonacci|Confirmed anchors|Linear retracements, midpoint regression|Partial|

These are earliest counts when denominators exist. Flat series can keep RSI or Stoch RSI unavailable. Existing regression tests exercise flat bars, zero activity, missing sessions and strict/research isolation separately. The independent oracle assumes positive prices and nondegenerate rolling windows. No native parity extension, tick VWAP or new broker evidence. Historical EMA200 remains gated.
