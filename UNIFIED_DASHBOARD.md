# AURUM AI — Market Intelligence

Run `./start.sh` and visit [the local dashboard](http://127.0.0.1:5173/). This is a read-only XAUUSD workspace. Start with the quote status and bar time, read the briefing and compare the ladder with the alignment matrix. The mobile layout puts the briefing first and lets the wider matrix scroll horizontally.

## Controls

- The menu opens Stream, Technicals, Zones, Patterns, Structure, Readiness, MT5 archive and CSV preview. The AURUM identity returns home. The separate [demo](http://127.0.0.1:5173/#preview) uses fictional data.
- First use selects M15, Strict and Smart Overview. Keys 1–5 select M1 through H4. A expands evidence and R refreshes. Preferences store theme, timeframe, chart preset and overlay names locally. Research is opt-in on each load.
- Choose Smart Overview for the nearest band on each side, EMA lines as available and up to three recent break or sweep markers. Clean Chart removes the preset drawings. Technical Analysis adds EMA, bands, RSI and MACD. Price Action adds swing connections, active pattern boundaries and retracements. Market Structure and Liquidity emphasizes structural events and potential liquidity areas. Customize with Layers.
- Drag and zoom the shared chart, inspect a marker, select a ladder row to outline a band, reset the view or expand to fill the window. Indicators share one time scale and crosshair. Geometry reflects the selected snapshot. Active bands extending across the plot are current references. Use replay for what was known earlier.
- Display in UTC, IST or the recognized broker profile. Cutoff input always uses UTC. Play advances nominal frame intervals, including through closures. Latest restores the stream. The timeline uses 5, 15, 60 or 240 minutes across frames. Pin a historical cutoff for stable pages.
- Simple mode keeps detail collapsed. Advanced loads the evidence panel on demand. News is unavailable. A dash means missing values. D1 remains disabled.

## Reproducible example

On the reviewed PostgreSQL database select strict M15 and apply 2026-12-22 10:50 UTC. The last M15 close at 10:45 was 3590.85. Internal structure was bearish with BOS at 3589.22. The MACD histogram moved from −0.336 to −0.044, indicating weaker negative momentum. The Hammer breakout and bullish M1 conflicted with bearish M5 and M15. Nearby bands were 3587.73–3590.35 and 3591.68–3592.18. Only 47 M15 observations were eligible, so longer technical studies were incomplete.

## Local verification

Chrome on the Vite development server at 1440×960, 1280×800, 390×844 and 360×760 had matching viewport and document widths. [Desktop capture](data/reports/phase65/desktop.png) and [mobile capture](data/reports/phase65/mobile.png) are local, ignored broker-derived artifacts.

|Observation|Measured result|
|---|---:|
|First navigation through visible briefing and chart canvas|2293 ms|
|Repeat navigation in the same tab|911 ms|
|Warm M15 live snapshot via Vite|188 ms / 45,179 decoded bytes|
|Historical M15 snapshot|811 ms / 34,410 decoded bytes|
|Apply cutoff through visible updated briefing|919 ms|
|16:06 UTC M1 close to visible automatic update|2305 ms including 807 ms snapshot request|
|Chrome reported used JS heap at replay|24,570,283 bytes|
|Age at receipt of seven live SSE messages|0.963–3.061 s|

Four distinct whole-second tick timestamps occurred in the seven messages. Age includes broker timing, sampling and repeated ticks. It cannot isolate network latency. Heap excludes native chart and renderer memory. These are single local observations without a load test. Chrome tests use the separate synthetic fixture database.

**Viva — Why can the header differ from the chart?** The bid and ask have a tick timestamp. The chart and ladder reference completed closes. Even the latest M15 close can precede the quote by nearly a full interval.

See [snapshot contract](MARKET_SNAPSHOT.md), [conditional scenarios](SCENARIO_ENGINE.md) and [ranking](EVENT_PRIORITIZATION.md).
