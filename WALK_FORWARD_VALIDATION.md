# Frozen 8.1 protocol

Use the 22 strict M15 sequences of publication 89aa5b2b in order. Reserve the last four before scoring. Use sequences 1–9 then 1–12 then 1–15 to forecast the next three each time. Repeat with trailing 500 eligible observations as a sensitivity check. Only direction 4 with expanding D and its four controls receives a separate recent check (19–22). No reselection. Apply Phase 7 walk with outcome + 900 seconds strictly before first validation prediction even at session breaks. Require 300 retained, 10 per training class and 90 validation rows. Report absent validation classes. Use all resolved classes including timeout. Preselect A price, B technical, C structure, D union. Require 20 observed varying training values per column. Median plus missing flags and standard scaling fitted inside training. L2 logistic C=0.1, seed 81. Compare majority, frequency, three-bar momentum at ±0.0005 and reversal, fixed rules softened to 90/5/5. Evaluate paired log loss by sequence. These small overlapping samples support exploration only.

**Viva — Why zero purged at session splits?** Complete label paths already end before the discontinuities. The same strict inequality removes five prior rows in a continuous four-bar example. The rolling prefix excludes earlier observations before purging. Each row below lists prediction times, not outcome times. The recent partition was used once under the fixed design and a deterministic reproduction. It is development evidence only. All classes were represented. Counts follow UP/DOWN/NEUTRAL or TARGET_FIRST/STOP_FIRST/TIMEOUT.

| Task | Fold | Train UTC | N | Classes | Purged | Validation UTC | N | Classes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| direction_4 expanding | 1 | 2026-11-23T02:45 to 2026-12-03T20:00 | 619 | 275/262/82 | 0 | 2026-12-04T02:45 to 2026-12-08T20:00 | 210 | 83/92/35 |
| direction_4 expanding | 2 | 2026-11-23T02:45 to 2026-12-08T20:00 | 829 | 358/354/117 | 0 | 2026-12-09T02:45 to 2026-12-11T20:00 | 210 | 95/88/27 |
| direction_4 expanding | 3 | 2026-11-23T02:45 to 2026-12-11T20:00 | 1039 | 453/442/144 | 0 | 2026-12-14T02:45 to 2026-12-16T20:00 | 210 | 79/98/33 |
| direction_4 rolling | 1 | 2026-11-24T15:00 to 2026-12-03T20:00 | 500 | 231/212/57 | 0 | 2026-12-04T02:45 to 2026-12-08T20:00 | 210 | 83/92/35 |
| direction_4 rolling | 2 | 2026-11-27T16:30 to 2026-12-08T20:00 | 500 | 228/201/71 | 0 | 2026-12-09T02:45 to 2026-12-11T20:00 | 210 | 95/88/27 |
| direction_4 rolling | 3 | 2026-12-02T17:45 to 2026-12-11T20:00 | 500 | 220/209/71 | 0 | 2026-12-14T02:45 to 2026-12-16T20:00 | 210 | 79/98/33 |
| direction_1 expanding | 1 | 2026-11-23T02:45 to 2026-12-03T20:45 | 646 | 246/238/162 | 0 | 2026-12-04T02:45 to 2026-12-08T20:45 | 219 | 80/83/56 |
| direction_1 expanding | 2 | 2026-11-23T02:45 to 2026-12-08T20:45 | 865 | 326/321/218 | 0 | 2026-12-09T02:45 to 2026-12-11T20:45 | 219 | 84/79/56 |
| direction_1 expanding | 3 | 2026-11-23T02:45 to 2026-12-11T20:45 | 1084 | 410/400/274 | 0 | 2026-12-14T02:45 to 2026-12-16T20:45 | 219 | 63/78/78 |
| direction_1 rolling | 1 | 2026-11-25T02:45 to 2026-12-03T20:45 | 500 | 194/179/127 | 0 | 2026-12-04T02:45 to 2026-12-08T20:45 | 219 | 80/83/56 |
| direction_1 rolling | 2 | 2026-11-30T05:30 to 2026-12-08T20:45 | 500 | 187/184/129 | 0 | 2026-12-09T02:45 to 2026-12-11T20:45 | 219 | 84/79/56 |
| direction_1 rolling | 3 | 2026-12-03T05:30 to 2026-12-11T20:45 | 500 | 194/184/122 | 0 | 2026-12-14T02:45 to 2026-12-16T20:45 | 219 | 63/78/78 |
| direction_8 expanding | 1 | 2026-11-23T02:45 to 2026-12-03T19:00 | 583 | 278/261/44 | 0 | 2026-12-04T02:45 to 2026-12-08T19:00 | 198 | 89/91/18 |
| direction_8 expanding | 2 | 2026-11-23T02:45 to 2026-12-08T19:00 | 781 | 367/352/62 | 0 | 2026-12-09T02:45 to 2026-12-11T19:00 | 198 | 90/91/17 |
| direction_8 expanding | 3 | 2026-11-23T02:45 to 2026-12-11T19:00 | 979 | 457/443/79 | 0 | 2026-12-14T02:45 to 2026-12-16T19:00 | 198 | 71/104/23 |
| direction_8 rolling | 1 | 2026-11-24T07:00 to 2026-12-03T19:00 | 500 | 243/218/39 | 0 | 2026-12-04T02:45 to 2026-12-08T19:00 | 198 | 89/91/18 |
| direction_8 rolling | 2 | 2026-11-27T08:30 to 2026-12-08T19:00 | 500 | 250/204/46 | 0 | 2026-12-09T02:45 to 2026-12-11T19:00 | 198 | 90/91/17 |
| direction_8 rolling | 3 | 2026-12-02T09:45 to 2026-12-11T19:00 | 500 | 248/211/41 | 0 | 2026-12-14T02:45 to 2026-12-16T19:00 | 198 | 71/104/23 |
| direction_16 expanding | 1 | 2026-11-23T02:45 to 2026-12-03T17:00 | 511 | 242/244/25 | 0 | 2026-12-04T02:45 to 2026-12-08T17:00 | 174 | 76/73/25 |
| direction_16 expanding | 2 | 2026-11-23T02:45 to 2026-12-08T17:00 | 685 | 318/317/50 | 0 | 2026-12-09T02:45 to 2026-12-11T17:00 | 174 | 83/79/12 |
| direction_16 expanding | 3 | 2026-11-23T02:45 to 2026-12-11T17:00 | 859 | 401/396/62 | 0 | 2026-12-14T02:45 to 2026-12-16T17:00 | 174 | 56/112/6 |
| direction_16 rolling | 1 | 2026-11-23T05:30 to 2026-12-03T17:00 | 500 | 234/243/23 | 0 | 2026-12-04T02:45 to 2026-12-08T17:00 | 174 | 76/73/25 |
| direction_16 rolling | 2 | 2026-11-26T05:30 to 2026-12-08T17:00 | 500 | 253/205/42 | 0 | 2026-12-09T02:45 to 2026-12-11T17:00 | 174 | 83/79/12 |
| direction_16 rolling | 3 | 2026-12-01T08:15 to 2026-12-11T17:00 | 500 | 260/196/44 | 0 | 2026-12-14T02:45 to 2026-12-16T17:00 | 174 | 56/112/6 |
| long_16 expanding | 1 | 2026-11-23T02:45 to 2026-12-03T20:15 | 584 | 184/342/58 | 0 | 2026-12-04T02:45 to 2026-12-08T19:45 | 199 | 61/116/22 |
| long_16 expanding | 2 | 2026-11-23T02:45 to 2026-12-08T19:45 | 783 | 245/458/80 | 0 | 2026-12-09T02:45 to 2026-12-11T19:00 | 200 | 80/107/13 |
| long_16 expanding | 3 | 2026-11-23T02:45 to 2026-12-11T19:00 | 983 | 325/565/93 | 0 | 2026-12-14T02:45 to 2026-12-16T19:45 | 200 | 48/136/16 |
| long_16 rolling | 1 | 2026-11-24T05:45 to 2026-12-03T20:15 | 500 | 168/289/43 | 0 | 2026-12-04T02:45 to 2026-12-08T19:45 | 199 | 61/116/22 |
| long_16 rolling | 2 | 2026-11-27T06:15 to 2026-12-08T19:45 | 500 | 173/275/52 | 0 | 2026-12-09T02:45 to 2026-12-11T19:00 | 200 | 80/107/13 |
| long_16 rolling | 3 | 2026-12-02T09:30 to 2026-12-11T19:00 | 500 | 188/270/42 | 0 | 2026-12-14T02:45 to 2026-12-16T19:45 | 200 | 48/136/16 |
| short_16 expanding | 1 | 2026-11-23T02:45 to 2026-12-03T19:45 | 570 | 133/363/74 | 0 | 2026-12-04T02:45 to 2026-12-08T18:00 | 195 | 49/110/36 |
| short_16 expanding | 2 | 2026-11-23T02:45 to 2026-12-08T18:00 | 765 | 182/473/110 | 0 | 2026-12-09T02:45 to 2026-12-11T17:30 | 196 | 52/133/11 |
| short_16 expanding | 3 | 2026-11-23T02:45 to 2026-12-11T17:30 | 961 | 234/606/121 | 0 | 2026-12-14T02:45 to 2026-12-16T20:45 | 197 | 66/114/17 |
| short_16 rolling | 1 | 2026-11-24T04:45 to 2026-12-03T19:45 | 500 | 118/318/64 | 0 | 2026-12-04T02:45 to 2026-12-08T18:00 | 195 | 49/110/36 |
| short_16 rolling | 2 | 2026-11-27T08:15 to 2026-12-08T18:00 | 500 | 107/319/74 | 0 | 2026-12-09T02:45 to 2026-12-11T17:30 | 196 | 52/133/11 |
| short_16 rolling | 3 | 2026-12-02T09:00 to 2026-12-11T17:30 | 500 | 113/331/56 | 0 | 2026-12-14T02:45 to 2026-12-16T20:45 | 197 | 66/114/17 |
| direction_4 recent | 1 | 2026-11-23T02:45 to 2026-12-16T20:00 | 1249 | 532/540/177 | 0 | 2026-12-17T02:45 to 2026-12-22T15:15 | 261 | 85/117/59 |
