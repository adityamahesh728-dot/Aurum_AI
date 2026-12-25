# Feature engineering X7.1

Every prediction uses the completed bar's UTC end. Read the [registry](FEATURE_DICTIONARY.md) for individual formulas. Close availability is reconstructed market time. A future live system must also enforce actual arrival and computation time.

## Price, studies and activity

For open 100, high 104, low 98 and close 103 after 100, return is 0.03, log return ln(1.03), range 6, signed body 3, upper wick fraction 1/6, lower 1/3, body fraction 1/2 and location 5/6. Flat spans and zero denominators produce null. Runs reset at discontinuities. Rolling extrema include the current completed bar. The default trailing windows are 1, 3, 5, 10, 20 and 50. Custom window sets must include 1.

Reuse [Phase 3](INDICATOR_FORMULAS.md) with arithmetic seeds, EMA alpha 2/(n+1), Wilder alpha 1/n, EMA9 MACD signal, population Bollinger SD and sample return SD. Relative volume uses the previous 20-bar mean. Percentiles use average tied rank minus one divided by 49, times 100. EMA200 requires 200 eligible observations. Crossover age starts at a change in spread sign. Tick counts measure quote activity. Only M1 exposes reported spread, converted at the reviewed MetaQuotes point size of 0.01. Aggregate minimums never stand in for executable quotes.

## Causal context

Phase 4 rates the active same-frame DBSCAN bands at each close with prior reactions and the current bar. Nearest distance is max(0, lower − C, C − upper). Strongest nearby uses the existing Phase 4 threshold. Local frame confluence can be constant because the local scorer sees one frame. M15 carries separate cross-frame proximity fields. Missing bands remain absent.

Phase 5 uses all detector families. Consume lifecycle events in time order, including removals. Select an active candidate by confirmation, then historical quality, then most recent detection. Keep individual candlestick flags and the active count. A final direction or later failure must never be copied onto an earlier candidate. Nominal categories remain strings. Only directional signs have ordinal meaning.

S6.5 observers run after that bar's updates. Internal and external signs need both anchors. Break ages use event confirmation time. Sweep penetration and rejection are ATR multiples. Distances measure observed proxy intervals. These observations provide no evidence of hidden orders. Regime uses Phase 3 classification with internal structure.

For M15, select the latest supporting close at or before prediction. Require age below one nominal source interval and source coverage within the uninterrupted M1 run. For example at 10:45 UTC, the H1 bar closing at 11:00 is excluded. A missing expected 10:00 close cannot be replaced by a 09:00 close. Counts of agreement and opposition require nonzero directions. Missing fields never become neutral votes.

UTC hour and weekday use sin and cos of 2πk/period. Dated broker windows require verified evidence available by prediction. Overlap also requires explicit complete coverage. None was supplied for this build, so session fields are missing. No news features are inferred.

**Viva — Why retain correlated inputs?** Dependency can vary by regime. Development diagnostics are descriptive. Any later selection belongs inside the training fold.
