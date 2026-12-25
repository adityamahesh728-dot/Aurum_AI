# One-position portfolio simulation

Each frame runs its own portfolio. None combines multiple frames into one account. Each entry uses one fixed initial risk unit, eight-bar A, the same reference costs and maximum concurrency one. At each confirmation sort by descending rule alignment, lexical strategy ID then signed side ascending. Commit once. A missing next open cannot promote a lower-priority hypothesis retroactively. Active positions block all other directions. A zero cooldown permits a fresh decision at the close of the exit bar. One extra bar requires waiting through another complete close.

Example: a position settling on bar 8 permits the next admission on bar 9 under immediate re-entry, or bar 10 with cooldown. The simulated ledger assigns a resolved outcome to its parent close. A censored position makes no realized cash entry and remains explicitly censored. The series is regular only within verified uninterrupted observed intervals. The visualization compresses missing wall time. No weekend prices, open-position marks, funding, leverage, Sharpe or annualized returns are invented.

The one-position design changes which observations are admitted and the amount of time at risk. Compare mean, drawdown, exposure and counts alongside totals. A change in cumulative R alone does not establish superiority.

| Frame | Cooldown bars | Entered | Settled | Net R | Mean R | Mean interval | Max DD | Exposure | Conflict skips | Occupied / cooldown |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M15 | 0 | 132 | 121 | 9.17 | 0.076 | -0.132 to 0.264 | 13.03 | 33.3% | 29 | 153 |
| M15 | 1 | 120 | 112 | 0.43 | 0.004 | -0.224 to 0.205 | 13.40 | 30.3% | 27 | 172 |
| M5 | 0 | 397 | 388 | -15.80 | -0.041 | -0.167 to 0.090 | 34.11 | 37.5% | 64 | 306 |
| M5 | 1 | 370 | 362 | -13.36 | -0.037 | -0.159 to 0.091 | 36.60 | 34.8% | 54 | 345 |
| M1 | 0 | 1422 | 1419 | -98.46 | -0.069 | -0.117 to -0.020 | 104.88 | 27.5% | 119 | 641 |
| M1 | 1 | 1365 | 1362 | -88.80 | -0.065 | -0.110 to -0.017 | 97.20 | 26.5% | 116 | 701 |

M15 immediate re-entry yielded +9.17R but its interval includes zero and one extra bar reduced the result to +0.43R. The M1 net interval remained negative. These observations provide no independent basis for selecting a cooldown.
