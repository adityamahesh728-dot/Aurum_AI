# Parameter stability and controlled gates

The 113 calls include 36 per frame and five extra M5 trailing variants. Each frame reruns the five control exits, A gross and adverse, mirrored A, seven elapsed caps, five objectives under two costs, nine single filters and two portfolio policies. Previously published cost matrices are read as controls. No threshold was selected. The same-path gross measure holds fills and settlement paths fixed. Zero-cost reruns change price barriers.

## M5 trailing exit

The original +10.0130R over 674 settlements fell to +0.0072R without its largest winner and −32.4450R without the five largest. All losing observations remained in these two sensitivity calculations. The separate symmetric 10% trimmed mean was −0.2532R and median −0.3789R. The trimmed statistic describes the distribution only. Ten of 22 sequences were positive.

| Change from original | Net R |
|---|---:|
| None |+10.01|
| ATR multiplier 0.8 |+28.60|
| ATR multiplier 1.2 |+4.92|
| Six bars |+14.16|
| Ten bars |+15.58|
| One-bar additional delay |−7.04|
| Elevated spread |−10.33|
| Elevated slippage |−2.03|
| Combined adverse |−23.88|

The multiplier scales both the initial stop distance and subsequent trailing ATR. It leaves signal generation unchanged. All estimates are vulnerable to concentration and correlated trades. The reference bootstrap interval for mean R spans −0.117 to +0.160.

## Single gates

Filters use only confirmation evidence. Risk is absolute reference minus structural invalidation. Expected price charge is the modeled spread plus 0.12. A signed trend regime must match the hypothesis. Setup age is reconstructed from first active detection with the original lifecycle. Duplicate suppression uses the linked event and direction within the continuity segment, falling back to group plus confirmation clock. Earliest same-clock input follows frozen registry order.

The original versus retained counts refer to actual entries in common. Removing an overlapping position can admit a previously blocked signal, shown as new. Coverage reduction is excluded original entries divided by original entries. Settled counts exclude unresolved and censored candidates. Identical retained paths have zero paired difference by construction. Selection changes the population. The table gives mean gross and net R over resulting settlements with uncertainty. No nonempty filter produced positive total R. In particular, the M1 ATR cost filter retained 377 of 2,058 original entries and admitted one replacement. The M15 higher-frame filter retained none.


### M15

| Gate | Original | Retained | Excluded | New | Reduction | Settled | Gross mean | Net mean | Mean interval |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| spread / confirmation risk <= .1 | 247 | 247 | 0 | 0 | 0.0% | 227 | -0.057 | -0.087 | -0.234 to 0.089 |
| expected price cost / ATR <= .1 | 247 | 247 | 0 | 0 | 0.0% | 227 | -0.057 | -0.087 | -0.234 to 0.089 |
| room >= initial confirmation risk | 247 | 60 | 187 | 3 | 75.7% | 55 | 0.023 | -0.013 | -0.364 to 0.262 |
| higher frames present and aligned | 247 | 0 | 247 | 0 | 100.0% | 0 | — | — | — |
| ADX >= 25 and signed slope positive | 247 | 103 | 144 | 6 | 58.3% | 92 | -0.138 | -0.167 | -0.451 to 0.148 |
| signed internal direction confirmed | 247 | 121 | 126 | 10 | 51.0% | 112 | -0.068 | -0.098 | -0.318 to 0.150 |
| signed trend regime | 247 | 88 | 159 | 12 | 64.4% | 84 | -0.078 | -0.107 | -0.390 to 0.196 |
| age <= two bars since first active | 247 | 237 | 10 | 2 | 4.0% | 219 | -0.063 | -0.093 | -0.239 to 0.078 |
| unique linked event per direction per segment or same-clock group | 247 | 239 | 8 | 2 | 3.2% | 221 | -0.068 | -0.099 | -0.237 to 0.063 |

### M5

| Gate | Original | Retained | Excluded | New | Reduction | Settled | Gross mean | Net mean | Mean interval |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| spread / confirmation risk <= .1 | 676 | 673 | 3 | 0 | 0.4% | 660 | 0.013 | -0.037 | -0.131 to 0.061 |
| expected price cost / ATR <= .1 | 676 | 665 | 11 | 0 | 1.6% | 654 | 0.016 | -0.033 | -0.125 to 0.063 |
| room >= initial confirmation risk | 676 | 184 | 492 | 5 | 72.8% | 185 | 0.018 | -0.044 | -0.222 to 0.155 |
| higher frames present and aligned | 676 | 237 | 439 | 1 | 64.9% | 231 | -0.187 | -0.241 | -0.412 to -0.065 |
| ADX >= 25 and signed slope positive | 676 | 252 | 424 | 8 | 62.7% | 251 | -0.029 | -0.074 | -0.242 to 0.085 |
| signed internal direction confirmed | 676 | 371 | 305 | 9 | 45.1% | 371 | -0.074 | -0.123 | -0.276 to 0.018 |
| signed trend regime | 676 | 173 | 503 | 5 | 74.4% | 176 | -0.144 | -0.183 | -0.407 to 0.015 |
| age <= two bars since first active | 676 | 628 | 48 | 3 | 7.1% | 619 | 0.035 | -0.016 | -0.110 to 0.085 |
| unique linked event per direction per segment or same-clock group | 676 | 641 | 35 | 7 | 5.2% | 637 | 0.003 | -0.047 | -0.150 to 0.061 |

### M1

| Gate | Original | Retained | Excluded | New | Reduction | Settled | Gross mean | Net mean | Mean interval |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| spread / confirmation risk <= .1 | 2058 | 1745 | 313 | 3 | 15.2% | 1743 | 0.005 | -0.083 | -0.122 to -0.043 |
| expected price cost / ATR <= .1 | 2058 | 377 | 1681 | 1 | 81.7% | 377 | -0.015 | -0.077 | -0.169 to 0.016 |
| room >= initial confirmation risk | 2058 | 855 | 1203 | 8 | 58.5% | 862 | 0.042 | -0.087 | -0.178 to 0.002 |
| higher frames present and aligned | 2058 | 1047 | 1011 | 2 | 49.1% | 1046 | -0.005 | -0.119 | -0.198 to -0.041 |
| ADX >= 25 and signed slope positive | 2058 | 805 | 1253 | 10 | 60.9% | 812 | 0.034 | -0.065 | -0.129 to -0.009 |
| signed internal direction confirmed | 2058 | 1140 | 918 | 14 | 44.6% | 1150 | -0.032 | -0.134 | -0.188 to -0.067 |
| signed trend regime | 2058 | 707 | 1351 | 15 | 65.6% | 719 | -0.033 | -0.127 | -0.210 to -0.048 |
| age <= two bars since first active | 2058 | 1842 | 216 | 20 | 10.5% | 1857 | 0.025 | -0.087 | -0.132 to -0.043 |
| unique linked event per direction per segment or same-clock group | 2058 | 2045 | 13 | 3 | 0.6% | 2043 | 0.015 | -0.095 | -0.138 to -0.051 |
