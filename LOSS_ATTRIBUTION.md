# Gross movement and modeled costs

The table decomposes the original eight-bar A reference ledger. Each settlement divides price movement and every charge by the same initial risk U. Same-path gross R minus spread/U, both adverse slips/U, fee/U, grid residue/U and known financing/U equals net R. Positive charge columns are deductions. The entry gap is signed next bid open minus confirmation reference, divided by U. It is a separate displacement diagnostic already reflected in entry. Timeout R is a subset of net R. Neither should be subtracted again.

| Frame | Same-path gross R | Spread R | Slippage R | Commission R | Net R | Mean charge / risk | Mean charge / ATR | Gross winners turned negative |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| M15 |−12.93|3.79|1.01|2.02|−19.75|3.00%|3.10%|1/87|
| M5 |+5.82|18.84|4.81|9.62|−27.44|5.02%|5.81%|3/281|
| M1 |+34.64|130.91|31.95|63.89|−192.11|11.04%|14.64%|42/849|

M15 lost on the modeled path even before charges. M5 and M1 had small gross gains overwhelmed by costs. Most damage came from reducing winners and deepening losses, even where the sign stayed unchanged. Stops within one ATR corresponded to mean cost burdens of 4.18%, 7.46% and 19.38% of risk respectively. Wider stops corresponded to 2.20%, 3.93% and 8.89%. These are descriptive strata, not causal effects of moving a stop.

## M1 fair value gap

The original cost-free rerun earned +53.3962R. Same-path gross was +53.9689R. Subtracting 65.2018R spread, 15.9925R slippage and 31.9849R commission leaves −59.2102R across 884 settlements. Mean charge was 0.128R, or 6.4% of the planned 2R distance. This ratio uses the stated objective rather than an expected future return. Of 371 gross winners, 21 turned negative. The uniform break-even cost was approximately 0.135 price units, below the 0.15 spread floor alone. A different cost regime can also change the trade path.

For a synthetic long from bid 100, entry 100.17 and stop 99 give U=1.17 and target 102.51. A high of 102.20 hits a cost-free target of 102 but misses 102.51. Timeout at bid 100.10 leaves 0.10 gross price movement and −0.17 net. The regression checks this divergence.

## Evidence and broker reconciliation

- Observed in the MetaQuotes-Demo terminal diagnostics: two digits, point 0.01. Two local quote captures on 21 December provided 451 and 196 connected observations. All recorded ask-minus-bid differences reconciled to 0.15. These polling observations can repeat quotes and are not representative of the entire month.
- Derived from the strict M1 study bars: spread minimum 0.09, median 0.15, upper quartile 0.19, 95th percentile 0.23 and maximum 2.61 price units. Candle spread does not identify the executable quote at a fill. Aggregated minimum spreads were excluded from cost estimation.
- Assumed model: bid OHLC, 0.01 execution grid, max(0.15, trailing 60 M1 median), 0.02 adverse slippage per side, 0.08 round-trip fee. No independent historical commission, slippage, trade tick size, tick value, lot size or swap proof. Unsupported financing is censored. A zero financing deduction on intraday settlements says nothing about the broker swap rate.
- A captured weekday quote/trade template shows 00:00–23:00 broker time. It cannot resolve historical midnight interruptions or holiday dates. Both calendar rules remain blocked.

## Optional read-only diagnostic on macOS

1. In MT5 use File → Open Data Folder. In Wine open MQL5 → Scripts. Copy mt5/AurumCosts101.mq5 there.
2. Open the copied script in MetaEditor. Compile with F7. Keep algorithmic trading disabled. Refresh Navigator → Scripts.
3. While connected to MetaQuotes-Demo, open XAUUSD M1 and run AurumCosts101 once. It is a script, so the attached exporter can remain in place.
4. Find MQL5/Files/Aurum/costs101_*.tsv. Review the current chart mode, trade grid, tick values, contract size, swap mode and fields, bid/ask and sessions. Preserve dated specification evidence. The script has not been compiled or run against this terminal during the study.
5. Commission remains unverified until a relevant dated fee schedule is available. Do not open an order for testing. A current specification cannot retrospectively authenticate historical terms.

## Per-rule accounting

An em dash denotes no settlements. The export includes conversion fractions, break-even cost, signed gaps and target-relative costs. Rounded columns may differ slightly.

| Frame | Strategy | n | Free rerun | Same gross | Spread | Slip | Fee | Net | Gap R | Timeout R | Cost / U | Cost / ATR | Cost / target | Break-even price | Converted |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M15 | pull | 5 | 5.73 | 5.38 | 0.07 | 0.02 | 0.04 | 5.26 | -0.04 | 2.29 | 2.4% | 3.3% | 1.2% | 12.010 | 0.0% |
| M15 | ema | 0 | — | — | — | — | — | — | — | — | — | — | — | — | — |
| M15 | momentum | 20 | 2.20 | 2.27 | 0.21 | 0.06 | 0.11 | 1.89 | 0.01 | 1.93 | 1.9% | 3.1% | 0.9% | 1.613 | 0.0% |
| M15 | retest | 8 | -0.59 | -0.56 | 0.10 | 0.03 | 0.05 | -0.74 | -0.01 | 2.29 | 2.3% | 3.2% | 1.1% | -0.836 | 0.0% |
| M15 | triangle | 0 | — | — | — | — | — | — | — | — | — | — | — | — | — |
| M15 | range | 9 | -5.83 | -5.73 | 0.12 | 0.03 | 0.07 | -5.96 | -0.01 | 0.10 | 2.5% | 3.5% | 1.2% | -6.977 | 0.0% |
| M15 | reject | 134 | -10.31 | -9.47 | 2.62 | 0.70 | 1.40 | -14.19 | -0.10 | 11.24 | 3.5% | 3.1% | 1.8% | -0.542 | 2.1% |
| M15 | double | 6 | -0.05 | -0.01 | 0.06 | 0.02 | 0.03 | -0.12 | -0.00 | -0.10 | 1.9% | 3.2% | 1.0% | -0.021 | 0.0% |
| M15 | shift | 0 | — | — | — | — | — | — | — | — | — | — | — | — | — |
| M15 | bands | 3 | -2.25 | -2.21 | 0.05 | 0.01 | 0.03 | -2.30 | -0.01 | -0.28 | 2.8% | 3.5% | 1.4% | -7.050 | — |
| M15 | sweep | 2 | 1.61 | 1.62 | 0.02 | 0.00 | 0.01 | 1.59 | 0.00 | -0.40 | 1.5% | 2.9% | 0.8% | 14.403 | 0.0% |
| M15 | gap | 37 | -1.95 | -1.66 | 0.51 | 0.14 | 0.27 | -2.57 | 0.04 | 6.63 | 2.5% | 3.1% | 1.2% | -0.490 | 0.0% |
| M15 | block | 3 | -2.59 | -2.56 | 0.03 | 0.01 | 0.02 | -2.61 | -0.00 | -0.60 | 1.7% | 2.8% | 0.9% | -13.186 | — |
| M15 | london | 0 | — | — | — | — | — | — | — | — | — | — | — | — | — |
| M15 | ny | 0 | — | — | — | — | — | — | — | — | — | — | — | — | — |
| M5 | pull | 10 | -2.61 | -3.91 | 0.26 | 0.07 | 0.14 | -4.39 | -0.19 | -0.25 | 4.7% | 5.4% | 2.4% | -2.239 | 0.0% |
| M5 | ema | 0 | — | — | — | — | — | — | — | — | — | — | — | — | — |
| M5 | momentum | 66 | -7.04 | -6.53 | 1.09 | 0.27 | 0.55 | -8.45 | 0.05 | 1.88 | 2.9% | 5.0% | 1.5% | -0.952 | 4.3% |
| M5 | retest | 37 | -4.89 | -4.50 | 0.76 | 0.20 | 0.40 | -5.86 | 0.07 | 4.39 | 3.7% | 6.0% | 1.8% | -0.909 | 0.0% |
| M5 | triangle | 9 | 5.80 | 5.78 | 0.19 | 0.05 | 0.10 | 5.45 | 0.01 | 4.48 | 3.7% | 6.6% | 1.9% | 4.655 | 0.0% |
| M5 | range | 39 | -1.10 | -0.82 | 0.77 | 0.20 | 0.40 | -2.18 | -0.08 | 4.02 | 3.5% | 6.0% | 1.8% | -0.165 | 0.0% |
| M5 | reject | 276 | 12.79 | 12.24 | 8.84 | 2.23 | 4.47 | -3.30 | -0.89 | 31.90 | 5.6% | 5.8% | 2.8% | 0.219 | 0.9% |
| M5 | double | 22 | 1.53 | 1.63 | 0.47 | 0.12 | 0.24 | 0.79 | 0.05 | 5.92 | 3.8% | 6.3% | 1.9% | 0.539 | 0.0% |
| M5 | shift | 7 | 0.45 | 0.51 | 0.16 | 0.04 | 0.08 | 0.23 | -0.00 | 0.27 | 4.0% | 6.2% | 2.0% | 0.492 | 0.0% |
| M5 | bands | 17 | 1.11 | 1.73 | 0.79 | 0.21 | 0.42 | 0.31 | 0.08 | 2.75 | 8.4% | 6.4% | 4.2% | 0.329 | 0.0% |
| M5 | sweep | 11 | 1.10 | 1.16 | 0.18 | 0.05 | 0.09 | 0.85 | 0.00 | 2.91 | 2.8% | 6.2% | 1.4% | 1.018 | 0.0% |
| M5 | gap | 149 | -2.96 | -2.82 | 4.81 | 1.23 | 2.47 | -11.33 | 0.01 | 17.89 | 5.7% | 5.8% | 2.9% | -0.091 | 1.6% |
| M5 | block | 20 | 1.01 | 1.35 | 0.52 | 0.13 | 0.27 | 0.43 | -0.12 | 5.65 | 4.6% | 5.7% | 2.3% | 0.407 | 0.0% |
| M5 | london | 0 | — | — | — | — | — | — | — | — | — | — | — | — | — |
| M5 | ny | 0 | — | — | — | — | — | — | — | — | — | — | — | — | — |
| M1 | pull | 64 | -15.59 | -12.84 | 3.64 | 0.86 | 1.73 | -19.06 | 0.10 | 1.38 | 9.7% | 14.3% | 4.9% | -0.595 | 10.5% |
| M1 | ema | 4 | -1.00 | -0.63 | 0.33 | 0.07 | 0.15 | -1.18 | 0.02 | 0.00 | 13.8% | 14.3% | 6.9% | -0.344 | 0.0% |
| M1 | momentum | 357 | 14.06 | 10.38 | 17.61 | 4.27 | 8.55 | -20.05 | -2.55 | 47.92 | 8.5% | 14.3% | 4.3% | 0.097 | 2.6% |
| M1 | retest | 145 | -13.90 | -12.45 | 7.15 | 1.72 | 3.44 | -24.77 | -0.78 | 15.57 | 8.5% | 14.6% | 4.2% | -0.290 | 4.9% |
| M1 | triangle | 29 | -4.30 | -3.66 | 1.40 | 0.33 | 0.65 | -6.04 | 0.06 | 1.37 | 8.2% | 14.5% | 4.1% | -0.450 | 0.0% |
| M1 | range | 180 | -16.90 | -15.58 | 8.58 | 2.06 | 4.12 | -30.33 | 0.29 | 20.28 | 8.2% | 15.2% | 4.1% | -0.302 | 2.9% |
| M1 | reject | 5 | -0.77 | -0.68 | 0.16 | 0.04 | 0.08 | -0.96 | 0.06 | 1.09 | 5.7% | 11.5% | 2.9% | -0.639 | 0.0% |
| M1 | double | 78 | 2.32 | 2.20 | 3.77 | 0.95 | 1.89 | -4.41 | 0.08 | 8.91 | 8.5% | 14.7% | 4.2% | 0.093 | 2.9% |
| M1 | shift | 13 | -0.50 | -0.27 | 0.63 | 0.16 | 0.32 | -1.39 | -0.11 | 1.80 | 8.6% | 14.9% | 4.3% | -0.067 | 0.0% |
| M1 | bands | 80 | 9.86 | 14.79 | 9.11 | 2.23 | 4.46 | -1.02 | 0.43 | 0.07 | 19.8% | 15.9% | 9.9% | 0.265 | 6.5% |
| M1 | sweep | 47 | 0.50 | -1.95 | 2.18 | 0.55 | 1.11 | -5.79 | -0.37 | 2.77 | 8.2% | 14.8% | 4.1% | -0.141 | 9.5% |
| M1 | gap | 884 | 53.40 | 53.97 | 65.20 | 15.99 | 31.98 | -59.21 | -3.40 | 121.50 | 12.8% | 14.5% | 6.4% | 0.135 | 5.7% |
| M1 | block | 167 | 1.46 | 1.37 | 11.16 | 2.71 | 5.41 | -17.90 | -0.42 | 18.80 | 11.5% | 14.9% | 5.8% | 0.020 | 7.5% |
| M1 | london | 0 | — | — | — | — | — | — | — | — | — | — | — | — | — |
| M1 | ny | 0 | — | — | — | — | — | — | — | — | — | — | — | — | — |

## Observed spread and modeled spread stress

Sorting by prior M1 median and changing the modeled spread answer different questions. The former partitions different observations. For example, the M5 group above 0.15 averaged +0.156R over 127 closes and the group at or below 0.15 averaged −0.088R over 536. On M15 there was only one settlement above 0.15. Such contrasts can reflect different volatility, session and strategy mixtures. They do not imply a higher charge improves a fixed opportunity. Compare the cost stress columns on the same frozen strategy inputs for that question.
