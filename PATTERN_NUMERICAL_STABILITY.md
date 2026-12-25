# Candle boundaries · P15.1

P5.1 binary subtraction at different price origins moves an exact 10% body across the threshold. Keep the original expected failure and all frozen feature calculations. The workspace adds a parallel candle_audit for the two-decimal grid. The primary historical pattern label may therefore differ.

Parse decimal price strings as exact fractions, divide by tick size and reject nonintegral ticks and invalid envelopes. Cross-multiply integers without epsilon. Require positive range and positive ATR with range ≥15% ATR. Body ≤10% is a doji family member. Above 10% through 35% with each wick ≥22% is a spinning top. Flat candles return no label. Never round an off-grid quote silently.

test_phase15 covers 9/10/11 body ticks in 100 at three origins and four tick sizes, flat to 100 million ticks, invalid precision and 43 family fixtures translated by 256 at scales 1, 2 and 8. All passed with equality classified as doji in the successor. These properties do not measure predictive accuracy.
