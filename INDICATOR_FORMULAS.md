# Indicator formulas and initialization

C, H and L denote the current completed close, high and low. Previous values use a one-bar lag. A period counts observed eligible bars within one continuous run. Every window trails its output. Missing inputs or a zero denominator yield null. The first eligible observation counts as bar one.

## Trend

- SMA(n) is the arithmetic mean of the last n closes for n = 20, 50 or 200.
- EMA(n) starts with SMA(n) on bar n. Update with E = previous E + α(C − previous E), α = 2/(n+1). The periods are 9, 20, 50, 100 and 200. A slope is E minus previous E in USD per bar. Its first value needs n+1 closes.
- True range is max(H−L, |H−previous C|, |L−previous C|). Use H−L on the first bar. Wilder smoothing uses the same mean seed as EMA and α = 1/n.
- Supertrend uses midpoint (H+L)/2 ± 3 times Wilder ATR10. On bar 10 initialize the upper line as active. Carry the smaller upper band unless the previous close exceeded the previous upper. Carry the larger lower band unless the previous close fell below the previous lower. A close above the carried upper switches to the lower line. A close below the carried lower switches back.
- Directional movement uses U = H−previous H and D = previous L−L. Positive DM is U if positive and greater than D. Negative DM uses D symmetrically. Otherwise use zero for that side. Ties contribute neither side. DI± = 100 times Wilder14(DM±) / Wilder14(TR), both starting on the first price change. DX = 100 |DI+−DI−| / (DI+ + DI−). ADX is Wilder14(DX), with a fresh seed after undefined DX. First possible DI and ADX are bars 15 and 28.

## Momentum

- RSI14 uses mean-seeded Wilder smoothing of positive and absolute negative close changes. RSI = 100 gain / (gain+loss). All gains give 100, all losses give 0, and zero total change is undefined. First result is bar 15.
- Stochastic RSI normalizes RSI14 in its last 14 values to 0–100. K is the trailing three-value mean and D is a three-value mean of K. Earliest results are bars 30 and 32. A flat range yields null.
- MACD = EMA12−EMA26. Signal = EMA9 of available MACD values. Histogram = MACD−signal. These start on bars 26, 34 and 34. A positive histogram describes a line above its signal even if both are below zero.
- ROC12 = 100(C / close twelve bars ago − 1), starting on bar 13.

## Volatility and activity

- ATR = Wilder14(TR). NATR = 100 ATR / C. First result is bar 14.
- Bollinger bands are SMA20 ± twice the 20-close population standard deviation. Width = 100(upper−lower)/SMA20. Percentage B = (C−lower)/(upper−lower), a fraction that may lie outside [0,1].
- Realized volatility is 100 times the sample standard deviation of 20 one-bar natural log returns. It starts at bar 21 and is expressed as a per-bar percentage without annualization.
- ATR, realized volatility and band width each receive a trailing percentile using the most recent 50 valid consecutive values including the current one. Use 100(rank−1)/(window−1), with average ranks for ties. A constant window ranks at 50. Earliest default ranks occur on bars 63, 70 and 69 respectively.
- Activity averages include the current bar over 20 and 50 bars. Relative volume divides current ticks by the preceding 20-bar average, excluding the current bar from its baseline. A spike starts at twice normal activity by default. A zero average yields null. Tick volume measures broker quote activity and cannot establish centralized gold volume.
- VWAP stays unavailable. Neither the session anchor nor a suitable traded-volume assumption has been approved. D1 stays withheld.

## Confirmed swings and retracements

With w = 2, evaluate the candidate two bars ago using the last five completed bars. Require a strictly higher high or lower low than every neighbor. Ties fail. Confirmation belongs to the final bar close. Compare the last two highs and last two lows for structure. Select the latest confirmed high and low at distinct times with a positive price range. For chronological anchors A then B, each retracement is B + r(A−B) for r in 0, 0.236, 0.382, 0.5, 0.618, 0.786 and 1. Price starts at B and retraces toward A. No overlay precedes B's confirmation. A candidate failing validation produces no levels.

## Signal smoothing choice

The default EMA9 signal remains unchanged. Selecting SMA9 uses the arithmetic mean of the latest nine valid MACD values, starting on bar 34. Signal, histogram, momentum, related events and classifications use the selected method. ATR14 remains Wilder-smoothed. The simple ATR comparison is a diagnostic only.
