# Strict publication sufficiency

Pinned 89aa5b2be149dd818d87e5b7236bb287f53fa3e1e0b8f996e01ccdfe5dcb7476. Counts use existing observed labels only. Core loss includes warm-up and eligibility failures. Direction order UP/DOWN/NEUTRAL. Barrier order TARGET_FIRST/STOP_FIRST/TIMEOUT. Other exclusions combine ambiguous and unresolved. Only M15 is authorized for the existing experimental folds. D1 has zero examples. Non-overlap selects earliest ending disjoint realized paths, allowing a shared endpoint. Excess counts observations excluded by this selection. The disjoint count is an overlap-only effective size proxy assuming independent blocks. Shared features and regime persistence can reduce effective information further.

|Frame|Target|Core loss|Censored|Other|Eligible|Classes|Sequences|Disjoint|Excess|UTC months|Regimes and volatility|
|---|---|---|---|---|---|---|---|---|---|---|---|
|H1|direction_4|308|87|0|80|34/37/9|21|21|59|{'2026-11': 20, '2026-12': 60}|{'Uncertain': 80, 'ATR% >=0.1': 80}|
|H1|direction_1|308|22|0|145|60/63/22|22|145|0|{'2026-11': 38, '2026-12': 107}|{'Uncertain': 145, 'ATR% >=0.1': 145}|
|H1|direction_8|308|167|0|0|0/0/0|0|0|0|{}|{}|
|H1|direction_16|308|167|0|0|0/0/0|0|0|0|{}|{}|
|H1|long_16|308|118|0|49|15/34/0|19|28|21|{'2026-11': 14, '2026-12': 35}|{'Uncertain': 49, 'ATR% >=0.1': 49}|
|H1|short_16|308|109|0|58|12/46/0|19|30|28|{'2026-11': 13, '2026-12': 45}|{'Uncertain': 58, 'ATR% >=0.1': 58}|
|H4|direction_4|106|0|0|0|0/0/0|0|0|0|{}|{}|
|H4|direction_1|106|0|0|0|0/0/0|0|0|0|{}|{}|
|H4|direction_8|106|0|0|0|0/0/0|0|0|0|{}|{}|
|H4|direction_16|106|0|0|0|0/0/0|0|0|0|{}|{}|
|H4|long_16|106|0|0|0|0/0/0|0|0|0|{}|{}|
|H4|short_16|106|0|0|0|0/0/0|0|0|0|{}|{}|
|M1|direction_4|308|88|0|28195|6904/7157/14134|22|7059|21136|{'2026-11': 7692, '2026-12': 20503}|{'Uncertain': 12162, 'ATR% >=0.1': 2570, 'ATR% <0.1': 25625, 'Low-volatility consolidation': 4037, 'Range-bound': 3922, 'Potential breakout': 558, 'High-volatility expansion': 2801, 'Trending upward': 2421, 'Trending downward': 2294}|
|M1|direction_1|308|22|0|28261|2896/2877/22488|22|28261|0|{'2026-11': 7710, '2026-12': 20551}|{'Uncertain': 12180, 'ATR% >=0.1': 2576, 'ATR% <0.1': 25685, 'Low-volatility consolidation': 4045, 'Range-bound': 3928, 'Potential breakout': 559, 'High-volatility expansion': 2827, 'Trending upward': 2424, 'Trending downward': 2298}|
|M1|direction_8|308|176|0|28107|8646/9017/10444|22|3528|24579|{'2026-11': 7668, '2026-12': 20439}|{'Uncertain': 12136, 'ATR% >=0.1': 2562, 'ATR% <0.1': 25545, 'Low-volatility consolidation': 4023, 'Range-bound': 3905, 'Potential breakout': 556, 'High-volatility expansion': 2785, 'Trending upward': 2417, 'Trending downward': 2285}|
|M1|direction_16|308|352|0|27931|9870/10425/7636|22|1753|26178|{'2026-11': 7620, '2026-12': 20311}|{'Uncertain': 12067, 'ATR% >=0.1': 2546, 'ATR% <0.1': 25385, 'Low-volatility consolidation': 3993, 'Range-bound': 3862, 'Potential breakout': 550, 'High-volatility expansion': 2781, 'Trending upward': 2406, 'Trending downward': 2272}|
|M1|long_16|308|98|48|28137|8811/18034/1292|22|7463|20674|{'2026-11': 7674, '2026-12': 20463}|{'Uncertain': 12142, 'ATR% >=0.1': 2557, 'ATR% <0.1': 25580, 'Low-volatility consolidation': 4031, 'Range-bound': 3914, 'Potential breakout': 557, 'High-volatility expansion': 2796, 'Trending upward': 2410, 'Trending downward': 2287}|
|M1|short_16|308|91|30|28162|8965/17748/1449|22|7451|20711|{'2026-11': 7683, '2026-12': 20479}|{'Uncertain': 12143, 'ATR% >=0.1': 2566, 'ATR% <0.1': 25596, 'Low-volatility consolidation': 4031, 'Range-bound': 3913, 'Potential breakout': 556, 'High-volatility expansion': 2804, 'Trending upward': 2420, 'Trending downward': 2295}|
|M15|direction_4|308|88|0|1510|617/657/236|22|388|1122|{'2026-11': 409, '2026-12': 1101}|{'Uncertain': 1314, 'ATR% >=0.1': 1510, 'Trending upward': 31, 'High-volatility expansion': 53, 'Trending downward': 55, 'Low-volatility consolidation': 16, 'Potential breakout': 2, 'Range-bound': 39}|
|M15|direction_1|308|22|0|1576|551/578/447|22|1576|0|{'2026-11': 427, '2026-12': 1149}|{'Uncertain': 1333, 'ATR% >=0.1': 1576, 'Trending upward': 43, 'High-volatility expansion': 59, 'Trending downward': 65, 'Low-volatility consolidation': 31, 'Potential breakout': 4, 'Range-bound': 41}|
|M15|direction_8|308|176|0|1422|601/674/147|22|193|1229|{'2026-11': 385, '2026-12': 1037}|{'Uncertain': 1280, 'ATR% >=0.1': 1422, 'Trending upward': 20, 'High-volatility expansion': 46, 'Trending downward': 38, 'Low-volatility consolidation': 6, 'Range-bound': 32}|
|M15|direction_16|308|352|0|1246|513/650/83|22|87|1159|{'2026-11': 337, '2026-12': 909}|{'Uncertain': 1196, 'ATR% >=0.1': 1246, 'Trending upward': 4, 'High-volatility expansion': 32, 'Range-bound': 10, 'Trending downward': 4}|
|M15|long_16|308|165|0|1433|423/883/127|22|343|1090|{'2026-11': 392, '2026-12': 1041}|{'Uncertain': 1282, 'ATR% >=0.1': 1433, 'Trending upward': 14, 'High-volatility expansion': 54, 'Trending downward': 39, 'Low-volatility consolidation': 11, 'Range-bound': 33}|
|M15|short_16|308|205|0|1393|375/846/172|22|363|1030|{'2026-11': 369, '2026-12': 1024}|{'Uncertain': 1270, 'ATR% >=0.1': 1393, 'Trending upward': 22, 'High-volatility expansion': 54, 'Trending downward': 21, 'Potential breakout': 1, 'Low-volatility consolidation': 2, 'Range-bound': 23}|
|M5|direction_4|308|88|0|5322|1971/2033/1318|22|1341|3981|{'2026-11': 1443, '2026-12': 3879}|{'Uncertain': 2699, 'ATR% >=0.1': 4645, 'Low-volatility consolidation': 773, 'Potential breakout': 105, 'Trending upward': 467, 'ATR% <0.1': 677, 'Range-bound': 519, 'High-volatility expansion': 488, 'Trending downward': 271}|
|M5|direction_1|308|22|0|5388|1443/1474/2471|22|5388|0|{'2026-11': 1461, '2026-12': 3927}|{'Uncertain': 2710, 'ATR% >=0.1': 4677, 'Low-volatility consolidation': 804, 'Potential breakout': 109, 'Trending upward': 477, 'ATR% <0.1': 711, 'Range-bound': 523, 'High-volatility expansion': 491, 'Trending downward': 274}|
|M5|direction_8|308|176|0|5234|2086/2202/946|22|670|4564|{'2026-11': 1419, '2026-12': 3815}|{'Uncertain': 2686, 'ATR% >=0.1': 4595, 'Low-volatility consolidation': 736, 'Potential breakout': 104, 'Trending upward': 445, 'ATR% <0.1': 639, 'Range-bound': 514, 'High-volatility expansion': 484, 'Trending downward': 265}|
|M5|direction_16|308|352|0|5058|2129/2338/591|22|325|4733|{'2026-11': 1371, '2026-12': 3687}|{'Uncertain': 2649, 'ATR% >=0.1': 4483, 'Low-volatility consolidation': 670, 'Potential breakout': 94, 'Trending upward': 410, 'ATR% <0.1': 575, 'Range-bound': 510, 'High-volatility expansion': 468, 'Trending downward': 257}|
|M5|long_16|308|102|0|5308|1623/3291/394|22|1349|3959|{'2026-11': 1443, '2026-12': 3865}|{'Uncertain': 2694, 'ATR% >=0.1': 4632, 'Low-volatility consolidation': 780, 'Potential breakout': 105, 'Trending upward': 455, 'ATR% <0.1': 676, 'Range-bound': 521, 'High-volatility expansion': 488, 'Trending downward': 265}|
|M5|short_16|308|122|0|5288|1510/3297/481|22|1373|3915|{'2026-11': 1440, '2026-12': 3848}|{'Uncertain': 2695, 'ATR% >=0.1': 4619, 'Low-volatility consolidation': 760, 'Potential breakout': 106, 'Trending upward': 460, 'ATR% <0.1': 669, 'Range-bound': 516, 'High-volatility expansion': 486, 'Trending downward': 265}|

For another contiguous sequence of L bars with w unavailable initial features, a fixed horizon h yields at most max(0,L−w−h) complete labels and roughly one disjoint observation per h bars. Barrier paths may terminate early. These estimates cannot count future eligibility in advance. See PREDICTIVE_RESEARCH_PROTOCOL.md for power assumptions.
