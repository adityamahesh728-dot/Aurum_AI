# Development feature diagnostics

Strict M15 direction 4, first nine training sequences, 619 eligible rows. No prospective outcomes. Registry, event timestamps, lineage and as-of constraints validated with validation.check. Missing inputs can indicate unavailable evidence. No imputation. Largest share ≥99% flags near constants among observed values. Half drift is second minus first chronological half mean in pooled standard deviations. Undefined for categorical, constant or insufficient columns. Descriptive only.

Exact varying duplicates [('close_location', 'position_1')]. Pairwise absolute Pearson ≥0.98 with at least 30 paired observations [('log_return_1', 'return_1', 1.0), ('log_return_3', 'return_3', 1.0), ('log_return_5', 'return_5', 1.0), ('log_return_10', 'return_10', 1.0), ('log_return_20', 'return_20', 1.0), ('log_return_50', 'return_50', 1.0), ('signed_body', 'return_1', 0.9995), ('signed_body', 'log_return_1', 0.9995), ('close_location', 'position_1', 1.0), ('slope9', 'ema_distance_9', 0.9998), ('slope20', 'ema_distance_20', 0.9998), ('slope50', 'ema_distance_50', 0.9999), ('natr', 'atr', 0.9968), ('return_sd', 'realized', 1.0), ('compression', 'expansion', -1.0), ('mss_age', 'bos_age', 0.9898), ('buy_liquidity', 'protected_high', 0.9932), ('sell_liquidity', 'protected_low', 0.9901), ('bull_visits', 'bull_fresh', -1.0)].

|Feature|Source|Missing|Distinct|Largest share|SD|Half drift|
|---|---|---|---|---|---|---|
|return_1|OHLC|0|619|0.002|0.002014|0.0611|
|log_return_1|OHLC|0|619|0.002|0.002013|0.0613|
|high_distance_1|OHLC|0|612|0.013|0.001271|-0.177|
|low_distance_1|OHLC|0|618|0.003|0.001372|-0.0362|
|position_1|OHLC|0|611|0.013|0.315|0.0817|
|return_3|OHLC|0|619|0.002|0.00351|0.0933|
|log_return_3|OHLC|0|619|0.002|0.003507|0.0938|
|high_distance_3|OHLC|0|616|0.006|0.00219|-0.161|
|low_distance_3|OHLC|0|619|0.002|0.00244|0.00181|
|position_3|OHLC|0|616|0.006|0.299|0.15|
|return_5|OHLC|0|619|0.002|0.004687|0.102|
|log_return_5|OHLC|0|619|0.002|0.004682|0.103|
|high_distance_5|OHLC|0|618|0.003|0.002847|-0.19|
|low_distance_5|OHLC|0|619|0.002|0.00322|-0.0197|
|position_5|OHLC|0|618|0.003|0.2981|0.168|
|return_10|OHLC|0|619|0.002|0.006907|0.0647|
|log_return_10|OHLC|0|619|0.002|0.006891|0.0666|
|high_distance_10|OHLC|0|618|0.003|0.00399|-0.231|
|low_distance_10|OHLC|0|619|0.002|0.004759|-0.0735|
|position_10|OHLC|0|618|0.003|0.3015|0.188|
|return_20|OHLC|54|565|0.002|0.009634|0.142|
|log_return_20|OHLC|54|565|0.002|0.009618|0.144|
|high_distance_20|OHLC|45|573|0.003|0.005494|-0.269|
|low_distance_20|OHLC|45|573|0.003|0.006619|-0.0499|
|position_20|OHLC|45|574|0.002|0.3037|0.165|
|return_50|OHLC|324|295|0.003|0.01537|0.809|
|log_return_50|OHLC|324|295|0.003|0.01532|0.809|
|high_distance_50|OHLC|315|303|0.007|0.00732|-0.517|
|low_distance_50|OHLC|315|304|0.003|0.01014|0.499|
|position_50|OHLC|315|304|0.003|0.3086|0.459|
|span|OHLC|0|532|0.006|5.796|-0.135|
|body|OHLC|0|508|0.008|5.04|-0.0554|
|signed_body|OHLC|0|560|0.005|7.28|0.0629|
|upper_wick|OHLC|0|600|0.032|0.2069|-0.051|
|lower_wick|OHLC|0|605|0.023|0.2044|-0.0109|
|body_ratio|OHLC|0|618|0.003|0.2601|0.0492|
|close_location|OHLC|0|611|0.013|0.315|0.0817|
|gap|OHLC|0|87|0.284|0.1657|-0.063|
|range_atr|OHLC|0|619|0.002|0.4584|0.0731|
|body_atr|OHLC|0|618|0.003|0.432|0.071|
|bull_run|OHLC|0|10|0.491|1.379|0.131|
|bear_run|OHLC|0|8|0.512|1.243|-0.0491|
|acceleration|OHLC|0|619|0.002|0.002861|-0.00124|
|ema_distance_9|P3 SMA-seeded EMA / Wilder 14 / EMA signal|0|619|0.002|0.002795|0.0961|
|ema_atr_9|P3 SMA-seeded EMA / Wilder 14 / EMA signal|0|619|0.002|0.8584|0.124|
|slope9|P3 SMA-seeded EMA / Wilder 14 / EMA signal|0|619|0.002|2.519|0.0969|
|ema_distance_20|P3 SMA-seeded EMA / Wilder 14 / EMA signal|45|574|0.002|0.004602|0.147|
|ema_atr_20|P3 SMA-seeded EMA / Wilder 14 / EMA signal|45|574|0.002|1.441|0.167|
|slope20|P3 SMA-seeded EMA / Wilder 14 / EMA signal|54|565|0.002|1.748|0.152|
|ema_distance_50|P3 SMA-seeded EMA / Wilder 14 / EMA signal|315|304|0.003|0.008395|0.579|
|ema_atr_50|P3 SMA-seeded EMA / Wilder 14 / EMA signal|315|304|0.003|2.639|0.623|
|slope50|P3 SMA-seeded EMA / Wilder 14 / EMA signal|324|295|0.003|1.24|0.557|
|ema_distance_100|P3 SMA-seeded EMA / Wilder 14 / EMA signal|619|0|0.000|nan|nan|
|ema_atr_100|P3 SMA-seeded EMA / Wilder 14 / EMA signal|619|0|0.000|nan|nan|
|slope100|P3 SMA-seeded EMA / Wilder 14 / EMA signal|619|0|0.000|nan|nan|
|ema_distance_200|P3 SMA-seeded EMA / Wilder 14 / EMA signal|619|0|0.000|nan|nan|
|ema_atr_200|P3 SMA-seeded EMA / Wilder 14 / EMA signal|619|0|0.000|nan|nan|
|slope200|P3 SMA-seeded EMA / Wilder 14 / EMA signal|619|0|0.000|nan|nan|
|rsi|P3 SMA-seeded EMA / Wilder 14 / EMA signal|0|619|0.002|12.53|-0.013|
|macd|P3 SMA-seeded EMA / Wilder 14 / EMA signal|99|520|0.002|9.45|0.269|
|signal|P3 SMA-seeded EMA / Wilder 14 / EMA signal|171|448|0.002|8.978|0.419|
|histogram|P3 SMA-seeded EMA / Wilder 14 / EMA signal|171|448|0.002|2.836|-0.114|
|adx|P3 SMA-seeded EMA / Wilder 14 / EMA signal|117|502|0.002|16.42|-0.192|
|plus_di|P3 SMA-seeded EMA / Wilder 14 / EMA signal|0|619|0.002|8.653|0.154|
|minus_di|P3 SMA-seeded EMA / Wilder 14 / EMA signal|0|619|0.002|7.227|0.143|
|roc|P3 SMA-seeded EMA / Wilder 14 / EMA signal|0|619|0.002|0.7648|0.0487|
|stoch_k|P3 SMA-seeded EMA / Wilder 14 / EMA signal|135|428|0.037|32.72|0.133|
|stoch_d|P3 SMA-seeded EMA / Wilder 14 / EMA signal|153|453|0.015|31.35|0.088|
|percent_b|P3 SMA-seeded EMA / Wilder 14 / EMA signal|45|574|0.002|0.3291|0.191|
|bandwidth|P3 SMA-seeded EMA / Wilder 14 / EMA signal|45|574|0.002|0.807|-0.247|
|atr|P3 SMA-seeded EMA / Wilder 14 / EMA signal|0|619|0.002|2.579|-0.441|
|natr|P3 SMA-seeded EMA / Wilder 14 / EMA signal|0|619|0.002|0.07225|-0.516|
|atr_pct|P3 SMA-seeded EMA / Wilder 14 / EMA signal|432|45|0.064|28.94|-0.0933|
|realized|P3 SMA-seeded EMA / Wilder 14 / EMA signal|54|565|0.002|0.07499|-0.222|
|relative_volume|P3 SMA-seeded EMA / Wilder 14 / EMA signal|54|565|0.002|0.2571|0.0104|
|ema_spread|P3 SMA-seeded EMA / Wilder 14 / EMA signal|315|304|0.003|16.38|0.9|
|cross|P3 SMA-seeded EMA / Wilder 14 / EMA signal|315|2|0.516|1.001|0.832|
|cross_age|P3 SMA-seeded EMA / Wilder 14 / EMA signal|600|16|0.105|4.993|1.3|
|rsi_change|P3 SMA-seeded EMA / Wilder 14 / EMA signal|9|610|0.002|4.363|0.0513|
|rsi_slope|P3 SMA-seeded EMA / Wilder 14 / EMA signal|27|592|0.002|2.426|0.0756|
|macd_change|P3 SMA-seeded EMA / Wilder 14 / EMA signal|180|439|0.002|0.6607|-0.0305|
|di_delta|P3 SMA-seeded EMA / Wilder 14 / EMA signal|0|619|0.002|15.01|0.0202|
|super_direction|P3 SMA-seeded EMA / Wilder 14 / EMA signal|0|2|0.501|1.001|0.539|
|squeeze|P3 SMA-seeded EMA / Wilder 14 / EMA signal|486|2|0.842|0.366|0.0132|
|return_sd|P3 SMA-seeded EMA / Wilder 14 / EMA signal|54|565|0.002|0.0007507|-0.221|
|expansion|P3 SMA-seeded EMA / Wilder 14 / EMA signal|0|2|0.700|0.4588|-0.00212|
|compression|P3 SMA-seeded EMA / Wilder 14 / EMA signal|0|2|0.700|0.4588|0.00212|
|tick_volume|M1 bar spread / quote ticks|0|580|0.005|1391|-0.626|
|tick_change|M1 bar spread / quote ticks|0|514|0.006|648.4|-0.0172|
|tick_pct|M1 bar spread / quote ticks|315|51|0.043|28.62|-0.26|
|spread_points|M1 bar spread / quote ticks|619|0|0.000|nan|nan|
|spread_usd|M1 bar spread / quote ticks|619|0|0.000|nan|nan|
|spread_atr|M1 bar spread / quote ticks|619|0|0.000|nan|nan|
|spread_pct|M1 bar spread / quote ticks|619|0|0.000|nan|nan|
|support_distance|P4 DBSCAN|317|255|0.159|29.84|0.762|
|support_atr|P4 DBSCAN|317|255|0.159|2.628|0.837|
|support_score|P4 DBSCAN|317|242|0.036|5.42|-0.184|
|support_touches|P4 DBSCAN|317|5|0.672|1.028|-0.572|
|support_age|P4 DBSCAN|317|41|0.060|9155|-0.158|
|support_width|P4 DBSCAN|317|19|0.132|2.348|-0.817|
|support_inside|P4 DBSCAN|317|2|0.841|0.3662|-0.0288|
|support_confluence|P4 DBSCAN|317|1|1.000|0|nan|
|support_strongest|P4 DBSCAN|375|213|0.131|12.91|-0.0548|
|support_pending|P4 DBSCAN|0|2|0.985|0.1198|0.0266|
|support_retest|P4 DBSCAN|0|2|0.922|0.2677|-0.0734|
|support_reversed|P4 DBSCAN|317|1|1.000|0|nan|
|resistance_distance|P4 DBSCAN|308|286|0.077|21.91|-0.261|
|resistance_atr|P4 DBSCAN|308|288|0.077|1.904|-0.133|
|resistance_score|P4 DBSCAN|308|264|0.023|5.55|-0.101|
|resistance_touches|P4 DBSCAN|308|5|0.588|1.114|0.453|
|resistance_age|P4 DBSCAN|308|52|0.055|1.12e+04|0.333|
|resistance_width|P4 DBSCAN|308|21|0.103|2.241|0.803|
|resistance_inside|P4 DBSCAN|308|2|0.923|0.2673|0.0649|
|resistance_confluence|P4 DBSCAN|308|1|1.000|0|nan|
|resistance_strongest|P4 DBSCAN|369|230|0.080|12.8|-0.182|
|resistance_pending|P4 DBSCAN|0|2|0.982|0.1322|0.024|
|resistance_retest|P4 DBSCAN|0|2|0.900|0.3005|0.0634|
|resistance_reversed|P4 DBSCAN|308|2|0.862|0.3457|0.684|
|zone_break|P4 DBSCAN|396|2|0.529|1.001|-0.109|
|rejection_age|P4 DBSCAN|238|43|0.139|8461|0.599|
|pattern_family|P5.1|9|3|0.959|nan|nan|
|pattern_type|P5.1|9|25|0.248|nan|nan|
|pattern_bias|P5.1|9|3|0.689|0.5585|-0.0469|
|pattern_maturity|P5.1|605|4|0.357|0.2348|1.4|
|pattern_quality|P5.1|9|51|0.170|15.97|-0.337|
|pattern_age|P5.1|9|16|0.159|3.205|-0.184|
|pattern_duration|P5.1|9|10|0.497|3.602|0.21|
|pattern_height|P5.1|9|195|0.018|0.8422|0.195|
|pattern_error|P5.1|594|7|0.240|0.08921|-0.0928|
|pattern_pivots|P5.1|9|3|0.959|1.039|0.207|
|pattern_state|P5.1|9|4|0.497|nan|nan|
|pattern_confirmed|P5.1|9|2|0.721|0.4487|0.00407|
|pattern_break_side|P5.1|179|2|0.541|0.9978|0.0995|
|pattern_retest|P5.1|9|2|0.503|0.5004|-0.0262|
|pattern_invalidation|P5.1|174|445|0.002|13.43|-0.037|
|pattern_confluence|P5.1|9|3|0.664|0.6129|-0.25|
|pattern_count|P5.1|0|16|0.145|2.752|0.226|
|pattern_conflict|P5.1|0|2|0.640|0.4805|0.448|
|candle_dragonfly_doji|P5.1|0|2|0.995|0.0695|-0.0467|
|candle_gravestone_doji|P5.1|0|2|0.998|0.04019|0.0803|
|candle_doji|P5.1|0|2|0.918|0.2752|-0.0832|
|candle_hammer|P5.1|0|2|0.992|0.08958|0.108|
|candle_hanging_man|P5.1|0|2|0.990|0.09805|0.131|
|candle_inverted_hammer|P5.1|0|2|0.990|0.09805|0.0656|
|candle_shooting_star|P5.1|0|2|0.985|0.1198|0.0266|
|candle_spinning_top|P5.1|0|2|0.903|0.2961|0.0208|
|candle_bullish_pin_bar|P5.1|0|2|0.974|0.1588|0.122|
|candle_bearish_pin_bar|P5.1|0|2|0.987|0.113|0.114|
|candle_marubozu|P5.1|0|2|0.955|0.208|0.0304|
|candle_inside_bar|P5.1|0|2|0.848|0.3592|-0.0913|
|candle_outside_bar|P5.1|0|2|0.910|0.2871|-0.00102|
|candle_bullish_engulfing|P5.1|0|2|0.977|0.1488|0.13|
|candle_bearish_engulfing|P5.1|0|2|0.974|0.1588|-0.000526|
|candle_bullish_harami|P5.1|0|2|0.981|0.138|-0.000454|
|candle_bearish_harami|P5.1|0|2|0.989|0.1058|0.0913|
|candle_tweezer_bottom|P5.1|0|2|0.979|0.1435|-0.023|
|candle_tweezer_top|P5.1|0|2|0.963|0.1893|0.0164|
|candle_morning_star|P5.1|0|2|0.995|0.0695|-0.14|
|candle_evening_star|P5.1|0|2|0.989|0.1058|-0.0309|
|candle_three_white_soldiers|P5.1|0|1|1.000|0|nan|
|candle_three_black_crows|P5.1|0|2|0.995|0.0695|-0.0467|
|internal|S6.5|58|3|0.469|0.7295|0.833|
|external|S6.5|272|3|0.712|0.5331|0.324|
|hh|S6.5|45|4|0.373|0.836|0.465|
|hl|S6.5|45|5|0.345|0.9145|0.731|
|lh|S6.5|45|4|0.357|0.8989|-0.244|
|ll|S6.5|45|5|0.413|0.8681|-0.482|
|bos_age|S6.5|272|52|0.046|1.06e+04|-0.643|
|choch_age|S6.5|364|39|0.051|8324|0.186|
|mss_age|S6.5|540|48|0.038|1.207e+04|-0.894|
|sweep_age|S6.5|255|68|0.036|1.365e+04|0.317|
|last_break|S6.5|78|2|0.523|0.9999|0.429|
|sweep_side|S6.5|255|2|0.596|0.9827|-0.204|
|protected_high|S6.5|470|147|0.013|20.74|-0.602|
|protected_low|S6.5|470|147|0.013|17.61|0.585|
|displacement|S6.5|284|32|0.090|0.6017|0.282|
|trend_age|S6.5|58|44|0.073|7979|0.542|
|dealing_position|S6.5|70|548|0.004|0.9776|0.198|
|sweep_penetration|S6.5|255|13|0.187|0.2273|0.871|
|sweep_rejection|S6.5|255|13|0.187|0.4178|-0.421|
|buy_liquidity|S6.5|119|482|0.036|15.42|-0.107|
|sell_liquidity|S6.5|103|510|0.014|19.21|-0.121|
|overlap|S6.5|0|11|0.352|2.455|0.067|
|confluence|S6.5|272|2|0.781|0.4142|0.22|
|swing|S6.5|12|8|0.222|nan|nan|
|region|S6.5|70|2|0.506|nan|nan|
|regime|S6.5|0|6|0.882|nan|nan|
|bull_fvg|S6.5|241|347|0.053|11.13|-0.0872|
|bull_width|S6.5|241|66|0.085|5.032|0.156|
|bull_fill|S6.5|241|35|0.540|0.2882|0.504|
|bull_age|S6.5|241|47|0.180|11.44|0.212|
|bull_block|S6.5|524|93|0.032|37.86|1.23|
|bull_fresh|S6.5|524|2|0.937|0.2445|-0.114|
|bull_visits|S6.5|524|2|0.937|0.2445|0.114|
|bear_fvg|S6.5|319|275|0.037|7.783|-0.153|
|bear_width|S6.5|319|58|0.127|3.06|0.738|
|bear_fill|S6.5|319|24|0.793|0.1785|0.0392|
|bear_age|S6.5|319|52|0.197|12.36|-0.667|
|bear_block|S6.5|531|83|0.057|24|0.579|
|bear_fresh|S6.5|531|2|0.784|0.4138|0.753|
|bear_visits|S6.5|531|5|0.784|1.017|-0.677|
|hour|UTC close|0|19|0.058|4.994|0.203|
|hour_sin|UTC close|0|19|0.058|0.7597|-0.212|
|hour_cos|UTC close|0|19|0.058|0.5542|-0.0742|
|weekday|UTC close|0|5|0.226|1.306|-0.00927|
|weekday_sin|UTC close|0|5|0.226|0.4642|0.0301|
|weekday_cos|UTC close|0|5|0.226|0.7658|-0.00392|
|since_open|UTC close|619|0|0.000|nan|nan|
|until_close|UTC close|619|0|0.000|nan|nan|
|session_overlap|UTC close|619|0|0.000|nan|nan|
|M1_internal|asof|0|3|0.447|0.7429|0.0346|
|M1_histogram|asof|0|619|0.002|0.6138|0.027|
|M1_rsi|asof|0|619|0.002|11.84|0.145|
|M1_natr|asof|0|619|0.002|0.02739|-0.319|
|M1_support_atr|asof|90|453|0.146|2.063|0.312|
|M1_resistance_atr|asof|96|455|0.132|2.016|0.0468|
|M1_age|asof|0|1|1.000|0|nan|
|M5_internal|asof|0|3|0.415|0.7588|0.0507|
|M5_histogram|asof|0|619|0.002|1.43|0.0994|
|M5_rsi|asof|0|619|0.002|11.78|0.19|
|M5_natr|asof|0|619|0.002|0.05206|-0.352|
|M5_support_atr|asof|104|448|0.132|2.539|0.165|
|M5_resistance_atr|asof|165|394|0.134|1.875|0.275|
|M5_age|asof|0|1|1.000|0|nan|
|H1_internal|asof|593|1|1.000|0|nan|
|H1_histogram|asof|619|0|0.000|nan|nan|
|H1_rsi|asof|405|59|0.019|17.76|0.567|
|H1_natr|asof|369|68|0.016|0.08857|-0.753|
|H1_support_atr|asof|619|0|0.000|nan|nan|
|H1_resistance_atr|asof|610|3|0.444|0.2704|nan|
|H1_age|asof|0|4|0.257|1017|0.00714|
|H4_internal|asof|619|0|0.000|nan|nan|
|H4_histogram|asof|619|0|0.000|nan|nan|
|H4_rsi|asof|619|0|0.000|nan|nan|
|H4_natr|asof|619|0|0.000|nan|nan|
|H4_support_atr|asof|619|0|0.000|nan|nan|
|H4_resistance_atr|asof|619|0|0.000|nan|nan|
|H4_age|asof|117|16|0.072|4122|0.0273|
|agreement|asof|363|3|0.551|0.6702|0.198|
|disagreement|asof|363|3|0.621|0.6242|-0.282|

F17 proposal only. Keep relative price action, technical distances, structure ages, pattern state, zone distance, normalized volatility and momentum in distinct families. Treat session context as unknown without verified boundaries. Exclude strategy conditions until separately timestamped and audited for target leakage. Fit scaling, missing indicators and any redundancy filtering only on training folds. Preserve frozen inputs. Event-time checks cannot establish actual delivery latency. Use forward feature availability telemetry separately.
