# One-risk accounting

Each trade models one initial risk unit U. R = modeled price result / U. Net cumulative R is the sum of conservative settled outcomes. A closed count includes ambiguous trades at the adverse bound. A separate optimistic sum substitutes the favorable bound. The ledger separates exclusions, censored positions and unresolved entries. Neither open P&L nor unknown outcomes are substituted as zeros in expectancy.

Win rate = positive outcomes / closed count. Profit factor = sum of positive R / absolute sum of negative R. Average win and loss use their own counts. Expectancy is mean R, including flats. No loss or empty denominator gives null for affected ratios. PositiveR and negativeR are the two sides of the modeled distribution. GrossR is the same-path price return before charges.

Equity E(k) = sum of R through exit k. Drawdown = max prior equity including zero − E(k). Duration is the longest run below a peak in settled observations. Recovery factor = total R / maximum drawdown. For +2, −1, −2, +1, +3 the final result is +3R, maximum drawdown 3R and duration three exits. Simultaneous settlements retain deterministic input order. This is a realized curve. Open risk and intrabar drawdowns may be larger.

Exposure is the fraction of selected bars occupied by at least one modeled position. MFE and MAE use signed observed excursions divided by initial risk. On the exit candle only opening and crossing prices are counted to avoid including post-exit extrema. Monthly cells sum realized UTC exit R. Optional account paths add a starting number of units without compounding. No monetary contract value is assumed.

The non-overlap proxy greedily selects entries after the last selected exit. Residual serial dependence remains possible. Without regular time-based equity returns Sharpe, Sortino and annualized claims are withheld.

**Viva — Can profit factor alone establish an edge?** No. It is sensitive to a small number of large wins, costs, censoring and selection across many comparisons.
