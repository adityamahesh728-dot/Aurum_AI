# Equivalent elapsed horizons

The original eight-bar controls span 8, 40 and 120 minutes on M1, M5 and M15. Here cap bars = registered minutes / frame minutes. Entry uses the next opening. A position reaching neither barrier exits at the cap close when observable. A missing interval ends eligibility immediately. Longer holds can block later signals.

Targets and stops include opening gaps. The target rate uses all conservative settlements including ambiguous adverse bounds. Median hit time runs from opening through the resolving observation's end. Censoring includes interrupted entries and horizons. Unresolved signals and overlap exclusions remain separate in the exports. MFE and MAE retain the engine's observed extrema convention. The 24-hour cap has no full-duration timeout on any frame. Its numbers describe early exits and censoring only.

## A · structural stop and 2R objective

| Frame | Minutes | Settled | Target | Stop | Timeout | Censored | Ambiguous | Hit min median | Mean R | Net R | Max MFE R | Min MAE R |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M15 | 30 | 296 | 17 | 61 | 218 | 10 | 0 | 16.0 | -0.029 | -8.60 | 2.00 | -1.00 |
| M15 | 60 | 266 | 23 | 95 | 148 | 16 | 0 | 22.0 | -0.081 | -21.54 | 2.00 | -1.00 |
| M15 | 120 | 227 | 37 | 115 | 75 | 28 | 0 | 47.0 | -0.087 | -19.75 | 2.01 | -1.00 |
| M15 | 240 | 204 | 50 | 130 | 24 | 37 | 0 | 80.5 | -0.099 | -20.22 | 2.01 | -1.00 |
| M15 | 480 | 191 | 55 | 134 | 2 | 49 | 0 | 82.0 | -0.130 | -24.79 | 2.01 | -1.00 |
| M15 | 720 | 189 | 55 | 134 | 0 | 51 | 0 | 82.0 | -0.138 | -26.16 | 2.01 | -1.00 |
| M15 | 1440 | 189 | 55 | 134 | 0 | 51 | 0 | 82.0 | -0.138 | -26.16 | 2.01 | -1.00 |
| M5 | 30 | 684 | 85 | 262 | 337 | 11 | 0 | 15.0 | -0.021 | -14.04 | 2.00 | -1.02 |
| M5 | 60 | 631 | 123 | 332 | 176 | 15 | 0 | 23.0 | -0.022 | -13.74 | 2.00 | -1.02 |
| M5 | 120 | 594 | 160 | 360 | 74 | 24 | 0 | 36.0 | -0.022 | -13.24 | 2.00 | -1.02 |
| M5 | 240 | 579 | 180 | 376 | 23 | 33 | 0 | 43.5 | -0.025 | -14.47 | 2.00 | -1.02 |
| M5 | 480 | 572 | 185 | 383 | 4 | 35 | 0 | 47.0 | -0.034 | -19.25 | 2.00 | -1.02 |
| M5 | 720 | 572 | 188 | 384 | 0 | 35 | 0 | 48.5 | -0.032 | -18.37 | 2.00 | -1.02 |
| M5 | 1440 | 572 | 188 | 384 | 0 | 35 | 0 | 48.5 | -0.032 | -18.37 | 2.00 | -1.02 |
| M1 | 30 | 1901 | 481 | 1241 | 176 | 9 | 3 | 8.0 | -0.147 | -280.15 | 2.94 | -1.13 |
| M1 | 60 | 1872 | 523 | 1285 | 61 | 9 | 3 | 9.0 | -0.151 | -282.73 | 2.94 | -1.13 |
| M1 | 120 | 1858 | 539 | 1305 | 11 | 10 | 3 | 10.0 | -0.158 | -292.77 | 2.11 | -1.13 |
| M1 | 240 | 1855 | 542 | 1309 | 1 | 11 | 3 | 10.0 | -0.161 | -299.24 | 2.11 | -1.13 |
| M1 | 480 | 1855 | 542 | 1310 | 0 | 11 | 3 | 10.0 | -0.162 | -300.52 | 2.11 | -1.13 |
| M1 | 720 | 1855 | 542 | 1310 | 0 | 11 | 3 | 10.0 | -0.162 | -300.52 | 2.11 | -1.13 |
| M1 | 1440 | 1855 | 542 | 1310 | 0 | 11 | 3 | 10.0 | -0.162 | -300.52 | 2.11 | -1.13 |

## Percentage objectives · two hours with frozen structural stop

These distances apply to executable modeled gold prices in either direction. Target and stop frequencies use conservative settlements. Censor rates use all signals including excluded signals. The reference and adverse paths can have different numbers of settlements. No objective was selected.

| Frame | Objective | Settled | Target | Stop | Hit rate | Stop rate | Censor rate | Median hit minutes | Mean R | Adverse mean R | Mean interval |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M15 | 0.1% up | 126 | 86 | 39 | 68.3% | 31.0% | 4.2% | 7.5 | -0.079 | -0.104 | -0.211 to 0.035 |
| M15 | 0.1% down | 167 | 109 | 52 | 65.3% | 31.1% | 2.8% | 7.0 | -0.074 | -0.087 | -0.212 to 0.040 |
| M15 | 0.25% up | 108 | 46 | 47 | 42.6% | 43.5% | 9.9% | 21.5 | -0.083 | -0.097 | -0.269 to 0.117 |
| M15 | 0.25% down | 149 | 67 | 63 | 45.0% | 42.3% | 2.8% | 23.0 | -0.018 | -0.027 | -0.161 to 0.100 |
| M15 | 0.5% up | 100 | 21 | 51 | 21.0% | 51.0% | 10.6% | 37.0 | -0.099 | -0.117 | -0.289 to 0.098 |
| M15 | 0.5% down | 133 | 30 | 64 | 22.6% | 48.1% | 5.5% | 50.0 | -0.009 | -0.022 | -0.183 to 0.170 |
| M15 | 0.75% up | 93 | 6 | 52 | 6.5% | 55.9% | 12.7% | 25.5 | -0.223 | -0.242 | -0.470 to 0.040 |
| M15 | 0.75% down | 128 | 14 | 64 | 10.9% | 50.0% | 6.1% | 56.0 | 0.011 | -0.016 | -0.232 to 0.276 |
| M15 | 1.0% up | 92 | 3 | 51 | 3.3% | 55.4% | 12.7% | 31.0 | -0.211 | -0.231 | -0.466 to 0.033 |
| M15 | 1.0% down | 128 | 10 | 64 | 7.8% | 50.0% | 6.1% | 47.0 | 0.050 | 0.035 | -0.230 to 0.375 |
| M5 | 0.1% up | 320 | 208 | 111 | 65.0% | 34.7% | 0.9% | 7.0 | 0.009 | -0.038 | -0.063 to 0.097 |
| M5 | 0.1% down | 392 | 224 | 168 | 57.1% | 42.9% | 0.5% | 8.0 | -0.099 | -0.124 | -0.190 to -0.029 |
| M5 | 0.25% up | 286 | 128 | 148 | 44.8% | 51.7% | 2.8% | 19.0 | 0.082 | 0.025 | -0.132 to 0.308 |
| M5 | 0.25% down | 352 | 118 | 215 | 33.5% | 61.1% | 2.6% | 20.0 | -0.126 | -0.152 | -0.276 to -0.011 |
| M5 | 0.5% up | 250 | 64 | 152 | 25.6% | 60.8% | 4.8% | 36.0 | 0.108 | 0.075 | -0.150 to 0.385 |
| M5 | 0.5% down | 305 | 39 | 199 | 12.8% | 65.2% | 3.1% | 53.0 | -0.137 | -0.163 | -0.354 to 0.066 |
| M5 | 0.75% up | 241 | 29 | 150 | 12.0% | 62.2% | 4.3% | 61.0 | 0.116 | 0.079 | -0.173 to 0.427 |
| M5 | 0.75% down | 298 | 18 | 195 | 6.0% | 65.4% | 2.9% | 65.0 | -0.082 | -0.112 | -0.342 to 0.163 |
| M5 | 1.0% up | 238 | 18 | 148 | 7.6% | 62.2% | 4.5% | 68.0 | 0.183 | 0.141 | -0.143 to 0.536 |
| M5 | 1.0% down | 296 | 8 | 194 | 2.7% | 65.5% | 2.9% | 77.5 | -0.066 | -0.095 | -0.358 to 0.227 |
| M1 | 0.1% up | 961 | 413 | 547 | 43.0% | 56.9% | 0.1% | 5.0 | -0.133 | -0.201 | -0.227 to -0.029 |
| M1 | 0.1% down | 1049 | 427 | 619 | 40.7% | 59.0% | 0.4% | 5.0 | -0.154 | -0.228 | -0.233 to -0.078 |
| M1 | 0.25% up | 832 | 220 | 606 | 26.4% | 72.8% | 0.4% | 15.0 | -0.078 | -0.153 | -0.253 to 0.136 |
| M1 | 0.25% down | 935 | 206 | 721 | 22.0% | 77.1% | 0.6% | 15.0 | -0.181 | -0.254 | -0.317 to -0.053 |
| M1 | 0.5% up | 735 | 104 | 589 | 14.1% | 80.1% | 0.9% | 30.0 | 0.012 | -0.054 | -0.321 to 0.368 |
| M1 | 0.5% down | 820 | 91 | 693 | 11.1% | 84.5% | 1.1% | 44.0 | -0.199 | -0.263 | -0.399 to 0.000 |
| M1 | 0.75% up | 702 | 45 | 585 | 6.4% | 83.3% | 1.3% | 33.0 | -0.070 | -0.135 | -0.418 to 0.321 |
| M1 | 0.75% down | 785 | 39 | 676 | 5.0% | 86.1% | 1.2% | 55.0 | -0.230 | -0.287 | -0.477 to 0.031 |
| M1 | 1.0% up | 690 | 24 | 581 | 3.5% | 84.2% | 1.6% | 38.0 | -0.106 | -0.170 | -0.401 to 0.199 |
| M1 | 1.0% down | 781 | 17 | 676 | 2.2% | 86.6% | 1.2% | 63.0 | -0.224 | -0.289 | -0.490 to 0.064 |

M5 bullish 1% produced +43.57R over 238 settlements, including 18 target hits, with an interval crossing zero. The bearish side lost 19.46R. This uses a common two-hour horizon. The original M5 eight-bar exit C allowed only 40 minutes. Differences also reflect changes in overlap and censoring. A gold price objective is unrelated to any promised account return.
