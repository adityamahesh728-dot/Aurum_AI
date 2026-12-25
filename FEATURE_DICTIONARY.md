# X7.1 • Feature dictionary

Generated from backend/app/ml/feature_registry.py. All 240 fields require Q7.1 scoped, closed, contiguous observations. The name with underscores expanded is the field definition and the following columns specify its calculation. O, H, L and C refer to the completed candle. Age in bars counts eligible intervals. Unless marked as seconds, USD or percentages, distances follow the formula. A dash denotes an unspecified bound. Minimum lookbacks are lower bounds. Event features also require confirmed evidence and can remain missing indefinitely.

For every row the availability time is its close. As-of inputs additionally store their own supporting close and age. The M15 context fields are only attached to M15. Spread fields are M1 only. All other fields apply to each selected frame. Missing inputs, uninitialized indicators, unavailable sessions and zero denominators remain null. Numeric flags use 0/1, signed states use −1/0/1 and category strings have no ordinal meaning. See [feature definitions](FEATURE_ENGINEERING.md).

**Viva — Does a lookback of 14 guarantee a pattern?** No. It only allows testing the detector once its baseline exists.

|Name|Formula or definition|Source|Minimum bars|Type|Bounds|
|---|---|---|---:|---|---|
|`return_1`|C/C[-1] − 1|OHLC|2|float|— … —|
|`log_return_1`|ln(C/C[-1])|OHLC|2|float|— … —|
|`high_distance_1`|(max(H) − C)/C over 1 bars|OHLC|1|float|0 … —|
|`low_distance_1`|(C − min(L))/C over 1 bars|OHLC|1|float|0 … —|
|`position_1`|(C − min(L))/(max(H) − min(L)) over 1 bars|OHLC|1|float|0 … 1|
|`return_3`|C/C[-3] − 1|OHLC|4|float|— … —|
|`log_return_3`|ln(C/C[-3])|OHLC|4|float|— … —|
|`high_distance_3`|(max(H) − C)/C over 3 bars|OHLC|3|float|0 … —|
|`low_distance_3`|(C − min(L))/C over 3 bars|OHLC|3|float|0 … —|
|`position_3`|(C − min(L))/(max(H) − min(L)) over 3 bars|OHLC|3|float|0 … 1|
|`return_5`|C/C[-5] − 1|OHLC|6|float|— … —|
|`log_return_5`|ln(C/C[-5])|OHLC|6|float|— … —|
|`high_distance_5`|(max(H) − C)/C over 5 bars|OHLC|5|float|0 … —|
|`low_distance_5`|(C − min(L))/C over 5 bars|OHLC|5|float|0 … —|
|`position_5`|(C − min(L))/(max(H) − min(L)) over 5 bars|OHLC|5|float|0 … 1|
|`return_10`|C/C[-10] − 1|OHLC|11|float|— … —|
|`log_return_10`|ln(C/C[-10])|OHLC|11|float|— … —|
|`high_distance_10`|(max(H) − C)/C over 10 bars|OHLC|10|float|0 … —|
|`low_distance_10`|(C − min(L))/C over 10 bars|OHLC|10|float|0 … —|
|`position_10`|(C − min(L))/(max(H) − min(L)) over 10 bars|OHLC|10|float|0 … 1|
|`return_20`|C/C[-20] − 1|OHLC|21|float|— … —|
|`log_return_20`|ln(C/C[-20])|OHLC|21|float|— … —|
|`high_distance_20`|(max(H) − C)/C over 20 bars|OHLC|20|float|0 … —|
|`low_distance_20`|(C − min(L))/C over 20 bars|OHLC|20|float|0 … —|
|`position_20`|(C − min(L))/(max(H) − min(L)) over 20 bars|OHLC|20|float|0 … 1|
|`return_50`|C/C[-50] − 1|OHLC|51|float|— … —|
|`log_return_50`|ln(C/C[-50])|OHLC|51|float|— … —|
|`high_distance_50`|(max(H) − C)/C over 50 bars|OHLC|50|float|0 … —|
|`low_distance_50`|(C − min(L))/C over 50 bars|OHLC|50|float|0 … —|
|`position_50`|(C − min(L))/(max(H) − min(L)) over 50 bars|OHLC|50|float|0 … 1|
|`span`|H − L|OHLC|1|float|0 … —|
|`body`|abs(C − O)|OHLC|1|float|0 … —|
|`signed_body`|C − O|OHLC|1|float|— … —|
|`upper_wick`|(H − max(O,C))/span|OHLC|1|float|0 … 1|
|`lower_wick`|(min(O,C) − L)/span|OHLC|1|float|0 … 1|
|`body_ratio`|body/span|OHLC|1|float|0 … 1|
|`close_location`|(C − L)/span|OHLC|1|float|0 … 1|
|`gap`|O − previous close|OHLC|2|float|— … —|
|`range_atr`|span/ATR14|OHLC|14|float|0 … —|
|`body_atr`|body/ATR14|OHLC|14|float|0 … —|
|`bull_run`|consecutive C>O|OHLC|1|float|0 … —|
|`bear_run`|consecutive C<O|OHLC|1|float|0 … —|
|`acceleration`|one-bar return minus prior one-bar return|OHLC|3|float|— … —|
|`ema_distance_9`|C/EMA9 − 1|P3 SMA-seeded EMA / Wilder 14 / EMA signal|9|float|— … —|
|`ema_atr_9`|(C − EMA9)/ATR14|P3 SMA-seeded EMA / Wilder 14 / EMA signal|14|float|— … —|
|`slope9`|EMA9 first difference|P3 SMA-seeded EMA / Wilder 14 / EMA signal|10|float|— … —|
|`ema_distance_20`|C/EMA20 − 1|P3 SMA-seeded EMA / Wilder 14 / EMA signal|20|float|— … —|
|`ema_atr_20`|(C − EMA20)/ATR14|P3 SMA-seeded EMA / Wilder 14 / EMA signal|20|float|— … —|
|`slope20`|EMA20 first difference|P3 SMA-seeded EMA / Wilder 14 / EMA signal|21|float|— … —|
|`ema_distance_50`|C/EMA50 − 1|P3 SMA-seeded EMA / Wilder 14 / EMA signal|50|float|— … —|
|`ema_atr_50`|(C − EMA50)/ATR14|P3 SMA-seeded EMA / Wilder 14 / EMA signal|50|float|— … —|
|`slope50`|EMA50 first difference|P3 SMA-seeded EMA / Wilder 14 / EMA signal|51|float|— … —|
|`ema_distance_100`|C/EMA100 − 1|P3 SMA-seeded EMA / Wilder 14 / EMA signal|100|float|— … —|
|`ema_atr_100`|(C − EMA100)/ATR14|P3 SMA-seeded EMA / Wilder 14 / EMA signal|100|float|— … —|
|`slope100`|EMA100 first difference|P3 SMA-seeded EMA / Wilder 14 / EMA signal|101|float|— … —|
|`ema_distance_200`|C/EMA200 − 1|P3 SMA-seeded EMA / Wilder 14 / EMA signal|200|float|— … —|
|`ema_atr_200`|(C − EMA200)/ATR14|P3 SMA-seeded EMA / Wilder 14 / EMA signal|200|float|— … —|
|`slope200`|EMA200 first difference|P3 SMA-seeded EMA / Wilder 14 / EMA signal|201|float|— … —|
|`rsi`|Wilder RSI14|P3 SMA-seeded EMA / Wilder 14 / EMA signal|15|float|0 … 100|
|`macd`|EMA12 − EMA26|P3 SMA-seeded EMA / Wilder 14 / EMA signal|26|float|— … —|
|`signal`|EMA9 of MACD|P3 SMA-seeded EMA / Wilder 14 / EMA signal|34|float|— … —|
|`histogram`|MACD − signal|P3 SMA-seeded EMA / Wilder 14 / EMA signal|34|float|— … —|
|`adx`|Wilder ADX14|P3 SMA-seeded EMA / Wilder 14 / EMA signal|28|float|0 … 100|
|`plus_di`|+DI14|P3 SMA-seeded EMA / Wilder 14 / EMA signal|15|float|0 … 100|
|`minus_di`|−DI14|P3 SMA-seeded EMA / Wilder 14 / EMA signal|15|float|0 … 100|
|`roc`|100 × 12-bar return|P3 SMA-seeded EMA / Wilder 14 / EMA signal|13|float|— … —|
|`stoch_k`|SMA3 of stochastic RSI14|P3 SMA-seeded EMA / Wilder 14 / EMA signal|30|float|0 … 100|
|`stoch_d`|SMA3 of K|P3 SMA-seeded EMA / Wilder 14 / EMA signal|32|float|0 … 100|
|`percent_b`|(C − lower)/(upper − lower)|P3 SMA-seeded EMA / Wilder 14 / EMA signal|20|float|— … —|
|`bandwidth`|400 × population SD20 / SMA20|P3 SMA-seeded EMA / Wilder 14 / EMA signal|20|float|0 … —|
|`atr`|Wilder mean true range 14|P3 SMA-seeded EMA / Wilder 14 / EMA signal|14|float|0 … —|
|`natr`|100 ATR/C|P3 SMA-seeded EMA / Wilder 14 / EMA signal|14|float|0 … —|
|`atr_pct`|ATR rank over 50|P3 SMA-seeded EMA / Wilder 14 / EMA signal|63|float|0 … 100|
|`realized`|100 × sample SD of 20 log returns|P3 SMA-seeded EMA / Wilder 14 / EMA signal|21|float|0 … —|
|`relative_volume`|ticks / previous 20-bar mean ticks|P3 SMA-seeded EMA / Wilder 14 / EMA signal|21|float|0 … —|
|`ema_spread`|EMA20 − EMA50|P3 SMA-seeded EMA / Wilder 14 / EMA signal|50|float|— … —|
|`cross`|sign(ema_spread)|P3 SMA-seeded EMA / Wilder 14 / EMA signal|50|float|-1 … 1|
|`cross_age`|bars since EMA spread sign change|P3 SMA-seeded EMA / Wilder 14 / EMA signal|51|float|0 … —|
|`rsi_change`|Δ RSI|P3 SMA-seeded EMA / Wilder 14 / EMA signal|16|float|— … —|
|`rsi_slope`|(RSI − RSI[-3])/3|P3 SMA-seeded EMA / Wilder 14 / EMA signal|18|float|— … —|
|`macd_change`|Δ histogram|P3 SMA-seeded EMA / Wilder 14 / EMA signal|35|float|— … —|
|`di_delta`|+DI − −DI|P3 SMA-seeded EMA / Wilder 14 / EMA signal|15|float|— … —|
|`super_direction`|sign(C − Supertrend(10,3))|P3 SMA-seeded EMA / Wilder 14 / EMA signal|10|float|-1 … 1|
|`squeeze`|bandwidth rank50 ≤ 10|P3 SMA-seeded EMA / Wilder 14 / EMA signal|69|float|0 … 1|
|`return_sd`|sample SD20 of simple returns|P3 SMA-seeded EMA / Wilder 14 / EMA signal|21|float|0 … —|
|`expansion`|ATR > prior ATR|P3 SMA-seeded EMA / Wilder 14 / EMA signal|15|float|0 … 1|
|`compression`|ATR < prior ATR|P3 SMA-seeded EMA / Wilder 14 / EMA signal|15|float|0 … 1|
|`tick_volume`|tick count|M1 bar spread / quote ticks|1|float|0 … —|
|`tick_change`|Δ ticks|M1 bar spread / quote ticks|2|float|— … —|
|`tick_pct`|tick rank over 50|M1 bar spread / quote ticks|50|float|0 … 100|
|`spread_points`|M1 reported points only|M1 bar spread / quote ticks|1|float|0 … —|
|`spread_usd`|M1 points × verified point size|M1 bar spread / quote ticks|1|float|0 … —|
|`spread_atr`|M1 spread USD/ATR|M1 bar spread / quote ticks|14|float|0 … —|
|`spread_pct`|M1 spread rank over 50|M1 bar spread / quote ticks|50|float|0 … 100|
|`support_distance`|support distance to nearest eligible band USD|P4 DBSCAN|14|float|0 … —|
|`support_atr`|support distance / ATR|P4 DBSCAN|14|float|0 … —|
|`support_score`|support Phase 4 evidence points|P4 DBSCAN|14|float|0 … 100|
|`support_touches`|support independent reactions|P4 DBSCAN|14|float|0 … —|
|`support_age`|support seconds since formation close|P4 DBSCAN|14|float|0 … —|
|`support_width`|support upper − lower|P4 DBSCAN|14|float|0 … —|
|`support_inside`|support distance = 0|P4 DBSCAN|14|float|0 … 1|
|`support_confluence`|support overlapping same-role frames including self|P4 DBSCAN|14|float|0 … —|
|`support_strongest`|support USD distance to strongest nearby band|P4 DBSCAN|14|float|0 … —|
|`support_pending`|support break pending|P4 DBSCAN|14|float|0 … 1|
|`support_retest`|support active retest observed|P4 DBSCAN|14|float|0 … 1|
|`support_reversed`|support role reversals > 0|P4 DBSCAN|14|float|0 … 1|
|`resistance_distance`|resistance distance to nearest eligible band USD|P4 DBSCAN|14|float|0 … —|
|`resistance_atr`|resistance distance / ATR|P4 DBSCAN|14|float|0 … —|
|`resistance_score`|resistance Phase 4 evidence points|P4 DBSCAN|14|float|0 … 100|
|`resistance_touches`|resistance independent reactions|P4 DBSCAN|14|float|0 … —|
|`resistance_age`|resistance seconds since formation close|P4 DBSCAN|14|float|0 … —|
|`resistance_width`|resistance upper − lower|P4 DBSCAN|14|float|0 … —|
|`resistance_inside`|resistance distance = 0|P4 DBSCAN|14|float|0 … 1|
|`resistance_confluence`|resistance overlapping same-role frames including self|P4 DBSCAN|14|float|0 … —|
|`resistance_strongest`|resistance USD distance to strongest nearby band|P4 DBSCAN|14|float|0 … —|
|`resistance_pending`|resistance break pending|P4 DBSCAN|14|float|0 … 1|
|`resistance_retest`|resistance active retest observed|P4 DBSCAN|14|float|0 … 1|
|`resistance_reversed`|resistance role reversals > 0|P4 DBSCAN|14|float|0 … 1|
|`zone_break`|latest broken role direction in 20 bars|P4 DBSCAN|14|float|-1 … 1|
|`rejection_age`|seconds since last zone rejection|P4 DBSCAN|14|float|0 … —|
|`pattern_family`|nominal family|P5.1|14|category|— … —|
|`pattern_type`|detector name|P5.1|14|category|— … —|
|`pattern_bias`|initial signed bias|P5.1|14|float|-1 … 1|
|`pattern_maturity`|detector maturity where defined|P5.1|14|float|— … —|
|`pattern_quality`|last observed quality points|P5.1|14|float|0 … 100|
|`pattern_age`|bars since detection|P5.1|14|float|0 … —|
|`pattern_duration`|formation bars|P5.1|14|float|0 … —|
|`pattern_height`|formation span / detection ATR|P5.1|14|float|0 … —|
|`pattern_error`|fit residual|P5.1|14|float|— … —|
|`pattern_pivots`|confirmed anchor count|P5.1|14|float|0 … —|
|`pattern_state`|current lifecycle|P5.1|14|category|— … —|
|`pattern_confirmed`|break observed|P5.1|14|float|0 … 1|
|`pattern_break_side`|direction of confirmed cross|P5.1|14|float|-1 … 1|
|`pattern_retest`|retest pending|P5.1|14|float|0 … 1|
|`pattern_invalidation`|absolute distance to invalidation USD|P5.1|14|float|0 … —|
|`pattern_confluence`|nearby roles at detection|P5.1|14|float|0 … —|
|`pattern_count`|active candidates|P5.1|14|float|0 … —|
|`pattern_conflict`|opposing active biases|P5.1|14|float|0 … 1|
|`candle_dragonfly_doji`|Dragonfly doji detected on close|P5.1|14|float|0 … 1|
|`candle_gravestone_doji`|Gravestone doji detected on close|P5.1|14|float|0 … 1|
|`candle_doji`|Doji detected on close|P5.1|14|float|0 … 1|
|`candle_hammer`|Hammer detected on close|P5.1|14|float|0 … 1|
|`candle_hanging_man`|Hanging man detected on close|P5.1|14|float|0 … 1|
|`candle_inverted_hammer`|Inverted hammer detected on close|P5.1|14|float|0 … 1|
|`candle_shooting_star`|Shooting star detected on close|P5.1|14|float|0 … 1|
|`candle_spinning_top`|Spinning top detected on close|P5.1|14|float|0 … 1|
|`candle_bullish_pin_bar`|Bullish pin bar detected on close|P5.1|14|float|0 … 1|
|`candle_bearish_pin_bar`|Bearish pin bar detected on close|P5.1|14|float|0 … 1|
|`candle_marubozu`|Marubozu detected on close|P5.1|14|float|0 … 1|
|`candle_inside_bar`|Inside bar detected on close|P5.1|14|float|0 … 1|
|`candle_outside_bar`|Outside bar detected on close|P5.1|14|float|0 … 1|
|`candle_bullish_engulfing`|Bullish engulfing detected on close|P5.1|14|float|0 … 1|
|`candle_bearish_engulfing`|Bearish engulfing detected on close|P5.1|14|float|0 … 1|
|`candle_bullish_harami`|Bullish harami detected on close|P5.1|14|float|0 … 1|
|`candle_bearish_harami`|Bearish harami detected on close|P5.1|14|float|0 … 1|
|`candle_tweezer_bottom`|Tweezer bottom detected on close|P5.1|14|float|0 … 1|
|`candle_tweezer_top`|Tweezer top detected on close|P5.1|14|float|0 … 1|
|`candle_morning_star`|Morning star detected on close|P5.1|14|float|0 … 1|
|`candle_evening_star`|Evening star detected on close|P5.1|14|float|0 … 1|
|`candle_three_white_soldiers`|Three white soldiers detected on close|P5.1|14|float|0 … 1|
|`candle_three_black_crows`|Three black crows detected on close|P5.1|14|float|0 … 1|
|`internal`|internal confirmed structural sign|S6.5|15|float|-1 … 1|
|`external`|external confirmed structural sign|S6.5|15|float|-1 … 1|
|`hh`|HH internal confirmations in trailing 20 bars|S6.5|20|float|0 … —|
|`hl`|HL internal confirmations in trailing 20 bars|S6.5|20|float|0 … —|
|`lh`|LH internal confirmations in trailing 20 bars|S6.5|20|float|0 … —|
|`ll`|LL internal confirmations in trailing 20 bars|S6.5|20|float|0 … —|
|`bos_age`|seconds since confirmed bos|S6.5|15|float|0 … —|
|`choch_age`|seconds since confirmed choch|S6.5|15|float|0 … —|
|`mss_age`|seconds since confirmed mss|S6.5|15|float|0 … —|
|`sweep_age`|seconds since confirmed sweep|S6.5|15|float|0 … —|
|`last_break`|latest structural break sign|S6.5|15|float|-1 … 1|
|`sweep_side`|latest rejection sign|S6.5|15|float|-1 … 1|
|`protected_high`|absolute distance to protected high USD|S6.5|15|float|0 … —|
|`protected_low`|absolute distance to protected low USD|S6.5|15|float|0 … —|
|`displacement`|latest displacement body / previous ATR|S6.5|15|float|0 … —|
|`trend_age`|seconds since internal direction established|S6.5|15|float|0 … —|
|`dealing_position`|(C − swing low)/(swing high − swing low)|S6.5|15|float|— … —|
|`sweep_penetration`|original penetration ATR|S6.5|15|float|0 … —|
|`sweep_rejection`|reclaimed distance ATR|S6.5|15|float|0 … —|
|`buy_liquidity`|nearest potential buy-side USD|S6.5|15|float|0 … —|
|`sell_liquidity`|nearest potential sell-side USD|S6.5|15|float|0 … —|
|`overlap`|overlapping active area pairs|S6.5|15|float|0 … —|
|`confluence`|internal and external agree on nonzero trend|S6.5|15|float|0 … —|
|`swing`|latest confirmed swing|S6.5|15|category|— … —|
|`region`|latest confirmed region|S6.5|15|category|— … —|
|`regime`|P3 classification with internal structure|S6.5|15|category|— … —|
|`bull_fvg`|bull nearest active gap USD|S6.5|15|float|0 … —|
|`bull_width`|bull gap width USD|S6.5|15|float|0 … —|
|`bull_fill`|bull maximum penetrated fraction|S6.5|15|float|0 … 1|
|`bull_age`|bull bars since gap confirmation|S6.5|15|float|0 … —|
|`bull_block`|bull nearest block proxy USD|S6.5|15|float|0 … —|
|`bull_fresh`|bull block is fresh|S6.5|15|float|0 … 1|
|`bull_visits`|bull block revisits|S6.5|15|float|0 … —|
|`bear_fvg`|bear nearest active gap USD|S6.5|15|float|0 … —|
|`bear_width`|bear gap width USD|S6.5|15|float|0 … —|
|`bear_fill`|bear maximum penetrated fraction|S6.5|15|float|0 … 1|
|`bear_age`|bear bars since gap confirmation|S6.5|15|float|0 … —|
|`bear_block`|bear nearest block proxy USD|S6.5|15|float|0 … —|
|`bear_fresh`|bear block is fresh|S6.5|15|float|0 … 1|
|`bear_visits`|bear block revisits|S6.5|15|float|0 … —|
|`hour`|UTC hour starting at zero|UTC close|1|float|0 … 23|
|`hour_sin`|sin(2π × hour/24)|UTC close|1|float|-1 … 1|
|`hour_cos`|cos(2π × hour/24)|UTC close|1|float|-1 … 1|
|`weekday`|UTC weekday starting at zero|UTC close|1|float|0 … 6|
|`weekday_sin`|sin(2π × weekday/7)|UTC close|1|float|-1 … 1|
|`weekday_cos`|cos(2π × weekday/7)|UTC close|1|float|-1 … 1|
|`since_open`|verified session minutes or overlap flag only|UTC close|1|float|0 … —|
|`until_close`|verified session minutes or overlap flag only|UTC close|1|float|0 … —|
|`session_overlap`|verified session minutes or overlap flag only|UTC close|1|float|0 … 1|
|`M1_internal`|M1 last eligible internal|asof|15|float|-1 … 1|
|`M1_histogram`|M1 last eligible histogram|asof|34|float|— … —|
|`M1_rsi`|M1 last eligible rsi|asof|15|float|0 … 100|
|`M1_natr`|M1 last eligible natr|asof|14|float|0 … —|
|`M1_support_atr`|M1 last eligible support_atr|asof|14|float|0 … —|
|`M1_resistance_atr`|M1 last eligible resistance_atr|asof|14|float|0 … —|
|`M1_age`|M1 last eligible age seconds|asof|1|float|0 … —|
|`M5_internal`|M5 last eligible internal|asof|15|float|-1 … 1|
|`M5_histogram`|M5 last eligible histogram|asof|34|float|— … —|
|`M5_rsi`|M5 last eligible rsi|asof|15|float|0 … 100|
|`M5_natr`|M5 last eligible natr|asof|14|float|0 … —|
|`M5_support_atr`|M5 last eligible support_atr|asof|14|float|0 … —|
|`M5_resistance_atr`|M5 last eligible resistance_atr|asof|14|float|0 … —|
|`M5_age`|M5 last eligible age seconds|asof|1|float|0 … —|
|`H1_internal`|H1 last eligible internal|asof|15|float|-1 … 1|
|`H1_histogram`|H1 last eligible histogram|asof|34|float|— … —|
|`H1_rsi`|H1 last eligible rsi|asof|15|float|0 … 100|
|`H1_natr`|H1 last eligible natr|asof|14|float|0 … —|
|`H1_support_atr`|H1 last eligible support_atr|asof|14|float|0 … —|
|`H1_resistance_atr`|H1 last eligible resistance_atr|asof|14|float|0 … —|
|`H1_age`|H1 last eligible age seconds|asof|1|float|0 … —|
|`H4_internal`|H4 last eligible internal|asof|15|float|-1 … 1|
|`H4_histogram`|H4 last eligible histogram|asof|34|float|— … —|
|`H4_rsi`|H4 last eligible rsi|asof|15|float|0 … 100|
|`H4_natr`|H4 last eligible natr|asof|14|float|0 … —|
|`H4_support_atr`|H4 last eligible support_atr|asof|14|float|0 … —|
|`H4_resistance_atr`|H4 last eligible resistance_atr|asof|14|float|0 … —|
|`H4_age`|H4 last eligible age seconds|asof|1|float|0 … —|
|`agreement`|count of supporting directions in agreement with M15|asof|15|float|0 … 4|
|`disagreement`|count of supporting directions in disagreement with M15|asof|15|float|0 … 4|
