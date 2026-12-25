# Generalization and data limits

The primary sample has 617 UP, 657 DOWN and 236 NEUTRAL. Of 1,510 eligible observations, 1,249 precede the already seen 261-row recent partition. Training sizes were 619, 829 and 1,039. The next three sequences each time contained 210 observations. All controls share those exact timestamps. Rows in a four-bar window overlap by up to three bars. There are nine validation sequences, with possible dependence across them. The development sample spans only weeks.

For Extra Trees G the validation minus training log losses were 0.1155, 0.0322 and 0.0572. The mean 0.0683 gap and uneven temporal performance imply some overfit risk. Hist G showed a 0.1311 gap. Higher accuracy did not produce uniformly reliable probabilities. Frequency ECE was 0.0431, Extra G 0.0433 and LR 0.1664. ECE measures absolute calibration error and cannot by itself show whether errors represent overconfidence.

Neutral share shifted from 35/210 to 27/210 to 33/210. The uncertain regime accounted for 536/630 observations. Only two observations were low-volatility. Compression is the overlapping Phase 7 flag for contracting ATR. It is not an exclusive eighth state. The observed regime differences below cannot support specialist training. For instance 22 high-volatility rows favored Extra G on loss, but 22 downtrend rows slightly favored frequency.

## Matched learning curve

Each point compares histories ending at the same validation boundary. The 500-row trailing results versus expanding sizes confound size with how old the data are. Different columns also cover different evaluation periods. No projected accuracy gain is justified. More independently verified sessions would improve uncertainty assessment and regime coverage.

## Historical review

The acquisition report covers 342,953 unique M1 candles. No new independent historic timezone, holiday or session evidence was identified from the existing diagnostics, readiness review and verified coverage. No archive promotions. The 67,049 protected rows stayed sealed. The current feed had 29,123 scoped M1 candles at 03:08 UTC on December 23. A later bounded count found 539 M1 and 35 M15 bars opening on or after the frozen cutoff and closed by 03:15 UTC. This excludes the M15 bar straddling the cutoff. These counts are live growth only. Zero new observations entered training. Keep prospective observations separate. Seek independent dated server-clock and session evidence and native bars through the existing demo terminal before reconsidering historical eligibility.

**Viva — Why avoid a winner claim after many comparisons?** Selecting the smallest noisy loss introduces selection bias. A separate frozen future window and acceptance rule are still required.


## Primary loss by training size and evaluation block

| Model | 500 → fold 1 | 619 → fold 1 | 500 → fold 2 | 829 → fold 2 | 500 → fold 3 | 1039 → fold 3 |
| --- | --- | --- | --- | --- | --- | --- |
| Cat-G | 1.0441 | 1.0321 | 1.0501 | 1.0301 | 1.0462 | 1.0212 |
| Extra-G | 1.0543 | 1.0542 | 1.0134 | 0.9877 | 1.0275 | 1.0150 |
| Hist-G | 1.0436 | 1.0381 | 1.0657 | 1.0354 | 1.0189 | 1.0245 |
| LGB-G | 1.0468 | 1.0335 | 1.0626 | 1.0379 | 1.0160 | 1.0231 |
| LR | 1.4273 | 1.2314 | 1.0638 | 0.9823 | 1.4650 | 1.1087 |
| RF-G | 1.0444 | 1.0323 | 1.0136 | 1.0018 | 1.0334 | 1.0250 |
| XGB-G | 1.0330 | 1.0286 | 1.0612 | 1.0327 | 1.0189 | 1.0220 |
| frequency | 1.0430 | 1.0342 | 0.9881 | 0.9882 | 1.0226 | 1.0217 |
| majority | 1.8533 | 1.8533 | 1.6882 | 1.6882 | 1.9084 | 1.9084 |
| momentum | 1.8671 | 1.8671 | 1.7845 | 1.7845 | 1.9772 | 1.9772 |
| reversal | 1.9084 | 1.9084 | 2.0047 | 2.0047 | 1.9222 | 1.9222 |

## Primary expanding regime loss

| Regime | N | frequency | LR | RF-G | Extra-G | Hist-G | XGB-G | LGB-G | Cat-G | Extra-E |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Compression | 412 | 1.0253 | 1.0952 | 1.0252 | 1.0287 | 1.0335 | 1.0298 | 1.0323 | 1.0277 | 1.0252 |
| High-volatility expansion | 22 | 0.8932 | 0.8262 | 0.8454 | 0.8417 | 0.8016 | 0.8266 | 0.7918 | 0.8674 | 0.8683 |
| Low-volatility consolidation | 2 | 1.3938 | 1.3006 | 1.5098 | 1.5100 | 1.5626 | 1.4890 | 1.5175 | 1.3404 | 1.4397 |
| Potential breakout | 0 | — | — | — | — | — | — | — | — | — |
| Range-bound | 35 | 1.1748 | 1.1416 | 1.1357 | 1.1566 | 1.1792 | 1.1658 | 1.1792 | 1.1179 | 1.1846 |
| Trending downward | 22 | 1.0469 | 1.0548 | 1.0861 | 1.0545 | 1.0907 | 1.0949 | 1.0898 | 1.0804 | 1.0497 |
| Trending upward | 13 | 1.1963 | 1.5925 | 1.2463 | 1.2269 | 1.1847 | 1.1968 | 1.1877 | 1.2310 | 1.1951 |
| Uncertain | 536 | 1.0021 | 1.1065 | 1.0092 | 1.0089 | 1.0245 | 1.0185 | 1.0237 | 1.0202 | 1.0018 |

## Calibration and generalization

| Algorithm | Mean gap | Mean confidence minus accuracy | Fit seconds including pilots | Peak process MiB |
| --- | --- | --- | --- | --- |
| Cat-G | 0.1073 | 0.0202 | 1.2506 | 259.2188 |
| Extra-A | 0.0401 | 0.0181 | 0.2089 | 259.2188 |
| Extra-B | 0.0500 | 0.0198 | 0.2029 | 259.2188 |
| Extra-C | 0.0609 | 0.0488 | 0.2182 | 259.2188 |
| Extra-D | 0.0393 | 0.0881 | 0.2126 | 259.2188 |
| Extra-E | 0.0268 | 0.0187 | 0.1831 | 259.2188 |
| Extra-F | 0.0545 | 0.0516 | 0.1842 | 259.2188 |
| Extra-G | 0.0683 | 0.0392 | 0.2891 | 259.2188 |
| Hist-G | 0.1311 | 0.0537 | 0.5514 | 259.2188 |
| LGB-G | 0.1218 | 0.0668 | 0.2865 | 259.2188 |
| RF-G | 0.1020 | 0.0592 | 0.3909 | 259.2188 |
| XGB-G | 0.1027 | 0.0487 | 0.4990 | 259.2188 |
