# Exploratory whole-sequence resampling

Require 30 settled observations across at least ten represented sequences. Otherwise withhold intervals. Draw the original number of sequence blocks with replacement 500 times using Python Random seed 1042. Preserve chronological exit order inside each block. Variable block lengths produce different path lengths. Recompute cumulative R, drawdown, longest losing streak, underwater duration, expectancy, win rate and profit factor per path. Report 2.5th, 50th and 97.5th percentiles. Omit profit factor bounds when any replicate has no losses.

The additional-cost stress subtracts (S + 2D × Uniform[0,2]) / U from each resampled outcome. It holds the original path fixed. The five execution scenarios separately recompute barriers. Ending equity in fixed risk units equals initial units plus cumulative R.

Screening 15 strategies × 5 exits × 3 frames × 2 directions already gives 450 cells before further slicing. A 5% familywise Bonferroni threshold would be approximately 0.000111. With only 500 draws and 22 sequences the exploratory intervals cannot establish simultaneous evidence. No corrected discovery or winning strategy is declared. Regime persistence across blocks, overlapping positions, missing sessions and unknown executable costs remain sources of uncertainty.

**Viva — Why resample whole sequences?** Shuffling individual trades destroys clusters of overlapping exposure, streaks and market conditions.
