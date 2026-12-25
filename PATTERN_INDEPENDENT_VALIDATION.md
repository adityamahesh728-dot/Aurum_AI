# Pattern audit · P5.1

Run the existing test_patterns suite plus test_independent14. The original 43 named cases cover valid formations, mirrored direction where applicable, 1x/4x scale, flat negatives, unavailable ATR, incomplete geometry, delayed pivots, overlap, confirmation, failure, expiry and censoring across the suite. Coverage varies by detector. Reusing that corpus supplies a regression baseline only.

The new metamorphic test independently predicts invariance when every OHLC and pivot price is translated by 256, holding ATR, time and volume fixed. 42 of 43 retained their expected name. The new doji near-miss fixture tests a small and a large body at constant range. No exhaustive independent human geometry oracle exists.

## Reproducible boundary defect

In backend/app/patterns/candlesticks.py, body divided by range is compared with 0.1. For open 100, close 100.2 and range 2, binary arithmetic gives 0.10000000000000142. After translation the ratio is 0.09999999999999432. The same mathematical candle moves from spinning top to doji. Both supply exactly 10% in decimal arithmetic. The translated case is a strict expected failure. Under a separately approved successor protocol, compute the inequality using integer quote ticks, test both sides and equality, and version the results. Changing it now would invalidate feature_store.code_version and the frozen collector.

The lifecycle suite distinguishes the detected drawing endpoint from the later confirmation close and checks event prefixes. A retrospective drawing still needs a visible confirmation time for interpretation. Visual chronology has not been independently inspected for every detector.

See HUMAN_EVALUATION_PROTOCOL.md. Blind mode shows only past candles in the participant view. The underlying localhost workspace response includes classifications, so this is display blinding for supervised participants. No independent annotations, inter-rater estimates or real-market accuracy are reported.

## Reproducible family-level stress matrix

For each original positive fixture apply an additive shift of 256 to all prices and pivots, then separately apply a tenfold ATR shock with zero body and zero range across every candle and remove pivots. The latter is an extreme negative control. Test name retention, not uniqueness.

|Family|Baseline named|Shifted named|Zero-range negative rejected|
|---|---|---|---|
|Hammer|Pass|Pass|Pass|
|Hanging man|Pass|Pass|Pass|
|Inverted hammer|Pass|Pass|Pass|
|Shooting star|Pass|Pass|Pass|
|Bullish pin bar|Pass|Pass|Pass|
|Bearish pin bar|Pass|Pass|Pass|
|Dragonfly doji|Pass|Pass|Pass|
|Gravestone doji|Pass|Pass|Pass|
|Bullish engulfing|Pass|Pass|Pass|
|Bearish engulfing|Pass|Pass|Pass|
|Morning star|Pass|Pass|Pass|
|Evening star|Pass|Pass|Pass|
|Three white soldiers|Pass|Pass|Pass|
|Three black crows|Pass|Pass|Pass|
|Bullish harami|Pass|Pass|Pass|
|Bearish harami|Pass|Pass|Pass|
|Tweezer bottom|Pass|Pass|Pass|
|Tweezer top|Pass|Pass|Pass|
|Marubozu|Pass|Pass|Pass|
|Inside bar|Pass|Pass|Pass|
|Outside bar|Pass|Pass|Pass|
|Doji|Pass|Pass|Pass|
|Spinning top|Pass|Fail|Pass|
|Double Top|Pass|Pass|Pass|
|Triple Top|Pass|Pass|Pass|
|Head and Shoulders|Pass|Pass|Pass|
|Rounding Bottom|Pass|Pass|Pass|
|Double Bottom|Pass|Pass|Pass|
|Triple Bottom|Pass|Pass|Pass|
|Inverse Head and Shoulders|Pass|Pass|Pass|
|Rounding Top|Pass|Pass|Pass|
|Ascending Channel|Pass|Pass|Pass|
|Descending Channel|Pass|Pass|Pass|
|Bull Flag|Pass|Pass|Pass|
|Bear Flag|Pass|Pass|Pass|
|Rectangle Consolidation|Pass|Pass|Pass|
|Ascending Triangle|Pass|Pass|Pass|
|Descending Triangle|Pass|Pass|Pass|
|Symmetrical Triangle|Pass|Pass|Pass|
|Bullish Pennant|Pass|Pass|Pass|
|Bearish Pennant|Pass|Pass|Pass|
|Rising Wedge|Pass|Pass|Pass|
|Falling Wedge|Pass|Pass|Pass|
