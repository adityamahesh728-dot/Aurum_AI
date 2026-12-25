# Research authorization and attrition

Phase 7 validation.py sets training=0 in each frame summary and sets training_authorized, prospective_test_frozen and training_protocol_approved false. No feature completeness test produced that zero. Keep those fields as historical preparation metadata. The Phase 8.1 offline runner grants a separate, narrow experimental scope.

- BLOCKED covers invalid clocks, mixed lineage, unverified timestamps, protected or synthetic history, unresolved ordering, insufficient folds and any unapproved target. Integrity failures abort the run. Staging and research-mode inputs require explicit future approval and a separate policy.
- EXPERIMENTAL RESEARCH permits strict X7.1, observed Y7.2, the six listed M15 tasks and the fixed walk protocol. No full-history fit.
- VALIDATION CANDIDATE would require stable improvements in probability scores and calibration against frequency across regimes, independent replication and review. None qualify.
- FORWARD TESTING requires a separately approved frozen prediction protocol and unseen observations. Feature capture alone never grants this status.
- DEPLOYMENT ELIGIBLE additionally requires independent forward evidence, operational, cost, risk and explicit human approval. No deployment path exists here.

The starting population is verified publication 89aa5b2b only. Of 342,953 acquired M1 rows, 28,591 verified M1 observations enter the publication. The other 314,362 include protected and uncertain history. These exclusions overlap. No staged inspection or inference of past DST from current offsets. Checksums and Phase 7 provenance, availability and time checks passed with zero rejected publication rows. Q7.1 requires return_1, RSI and positive ATR. H4 lacks enough consecutive bars. Missing EMA200 and unavailable higher frames impose no additional exclusions. Individual optional column availability is stored per fold.

Read left to right. Core through unresolved are successive deductions. Absent means no applicable label. Observed minus authorized gives the scope exclusion. Deployment count is zero throughout. Each task reuses the frame population. For example 1,906 − 308 − 88 = 1,510 for direction 4. Only 22 sequences span roughly a month, and adjacent four-bar outcomes share three bars. There is no claim of 1,510 independent trials.

**Viva — Why retain warm-up restrictions?** Removing them changes both the quality population and the meaning of ATR-scaled targets.

| Frame | Task | Start | Core loss | Absent | Censored | Ambiguous | Unresolved | Observed | Authorized |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | breakout_16 | 475 | 308 | 164 | 2 | 0 | 0 | 1 | 0 |
| H1 | direction_1 | 475 | 308 | 0 | 22 | 0 | 0 | 145 | 0 |
| H1 | direction_16 | 475 | 308 | 0 | 167 | 0 | 0 | 0 | 0 |
| H1 | direction_4 | 475 | 308 | 0 | 87 | 0 | 0 | 80 | 0 |
| H1 | direction_8 | 475 | 308 | 0 | 167 | 0 | 0 | 0 | 0 |
| H1 | long_16 | 475 | 308 | 0 | 118 | 0 | 0 | 49 | 0 |
| H1 | minus_one_1 | 475 | 308 | 0 | 22 | 0 | 0 | 145 | 0 |
| H1 | minus_one_16 | 475 | 308 | 0 | 146 | 0 | 0 | 21 | 0 |
| H1 | minus_one_4 | 475 | 308 | 0 | 84 | 0 | 0 | 83 | 0 |
| H1 | minus_one_8 | 475 | 308 | 0 | 146 | 0 | 0 | 21 | 0 |
| H1 | plus_one_1 | 475 | 308 | 0 | 22 | 0 | 0 | 145 | 0 |
| H1 | plus_one_16 | 475 | 308 | 0 | 141 | 0 | 0 | 26 | 0 |
| H1 | plus_one_4 | 475 | 308 | 0 | 79 | 0 | 0 | 88 | 0 |
| H1 | plus_one_8 | 475 | 308 | 0 | 141 | 0 | 0 | 26 | 0 |
| H1 | resistance_16 | 475 | 308 | 167 | 0 | 0 | 0 | 0 | 0 |
| H1 | short_16 | 475 | 308 | 0 | 109 | 0 | 0 | 58 | 0 |
| H1 | support_16 | 475 | 308 | 167 | 0 | 0 | 0 | 0 | 0 |
| H1 | volatility_1 | 475 | 308 | 0 | 22 | 0 | 0 | 145 | 0 |
| H1 | volatility_16 | 475 | 308 | 0 | 167 | 0 | 0 | 0 | 0 |
| H1 | volatility_4 | 475 | 308 | 0 | 87 | 0 | 0 | 80 | 0 |
| H1 | volatility_8 | 475 | 308 | 0 | 167 | 0 | 0 | 0 | 0 |
| H4 | breakout_16 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | direction_1 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | direction_16 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | direction_4 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | direction_8 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | long_16 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | minus_one_1 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | minus_one_16 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | minus_one_4 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | minus_one_8 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | plus_one_1 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | plus_one_16 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | plus_one_4 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | plus_one_8 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | resistance_16 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | short_16 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | support_16 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | volatility_1 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | volatility_16 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | volatility_4 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| H4 | volatility_8 | 106 | 106 | 0 | 0 | 0 | 0 | 0 | 0 |
| M1 | breakout_16 | 28591 | 308 | 25747 | 4 | 0 | 45 | 2487 | 0 |
| M1 | direction_1 | 28591 | 308 | 0 | 22 | 0 | 0 | 28261 | 0 |
| M1 | direction_16 | 28591 | 308 | 0 | 352 | 0 | 0 | 27931 | 0 |
| M1 | direction_4 | 28591 | 308 | 0 | 88 | 0 | 0 | 28195 | 0 |
| M1 | direction_8 | 28591 | 308 | 0 | 176 | 0 | 0 | 28107 | 0 |
| M1 | long_16 | 28591 | 308 | 0 | 98 | 48 | 0 | 28137 | 0 |
| M1 | minus_one_1 | 28591 | 308 | 0 | 22 | 0 | 0 | 28261 | 0 |
| M1 | minus_one_16 | 28591 | 308 | 0 | 352 | 0 | 0 | 27931 | 0 |
| M1 | minus_one_4 | 28591 | 308 | 0 | 88 | 0 | 0 | 28195 | 0 |
| M1 | minus_one_8 | 28591 | 308 | 0 | 176 | 0 | 0 | 28107 | 0 |
| M1 | plus_one_1 | 28591 | 308 | 0 | 22 | 0 | 0 | 28261 | 0 |
| M1 | plus_one_16 | 28591 | 308 | 0 | 352 | 0 | 0 | 27931 | 0 |
| M1 | plus_one_4 | 28591 | 308 | 0 | 88 | 0 | 0 | 28195 | 0 |
| M1 | plus_one_8 | 28591 | 308 | 0 | 176 | 0 | 0 | 28107 | 0 |
| M1 | resistance_16 | 28591 | 308 | 25197 | 17 | 0 | 74 | 2995 | 0 |
| M1 | short_16 | 28591 | 308 | 0 | 91 | 30 | 0 | 28162 | 0 |
| M1 | support_16 | 28591 | 308 | 24855 | 52 | 0 | 85 | 3291 | 0 |
| M1 | volatility_1 | 28591 | 308 | 0 | 22 | 0 | 0 | 28261 | 0 |
| M1 | volatility_16 | 28591 | 308 | 0 | 352 | 0 | 0 | 27931 | 0 |
| M1 | volatility_4 | 28591 | 308 | 0 | 88 | 0 | 0 | 28195 | 0 |
| M1 | volatility_8 | 28591 | 308 | 0 | 176 | 0 | 0 | 28107 | 0 |
| M15 | breakout_16 | 1906 | 308 | 1455 | 13 | 0 | 5 | 125 | 0 |
| M15 | direction_1 | 1906 | 308 | 0 | 22 | 0 | 0 | 1576 | 1576 |
| M15 | direction_16 | 1906 | 308 | 0 | 352 | 0 | 0 | 1246 | 1246 |
| M15 | direction_4 | 1906 | 308 | 0 | 88 | 0 | 0 | 1510 | 1510 |
| M15 | direction_8 | 1906 | 308 | 0 | 176 | 0 | 0 | 1422 | 1422 |
| M15 | long_16 | 1906 | 308 | 0 | 165 | 0 | 0 | 1433 | 1433 |
| M15 | minus_one_1 | 1906 | 308 | 0 | 22 | 0 | 0 | 1576 | 0 |
| M15 | minus_one_16 | 1906 | 308 | 0 | 342 | 0 | 0 | 1256 | 0 |
| M15 | minus_one_4 | 1906 | 308 | 0 | 88 | 0 | 0 | 1510 | 0 |
| M15 | minus_one_8 | 1906 | 308 | 0 | 175 | 0 | 0 | 1423 | 0 |
| M15 | plus_one_1 | 1906 | 308 | 0 | 22 | 0 | 0 | 1576 | 0 |
| M15 | plus_one_16 | 1906 | 308 | 0 | 316 | 0 | 0 | 1282 | 0 |
| M15 | plus_one_4 | 1906 | 308 | 0 | 86 | 0 | 0 | 1512 | 0 |
| M15 | plus_one_8 | 1906 | 308 | 0 | 166 | 0 | 0 | 1432 | 0 |
| M15 | resistance_16 | 1906 | 308 | 1513 | 25 | 0 | 0 | 60 | 0 |
| M15 | short_16 | 1906 | 308 | 0 | 205 | 0 | 0 | 1393 | 1393 |
| M15 | support_16 | 1906 | 308 | 1462 | 32 | 0 | 6 | 98 | 0 |
| M15 | volatility_1 | 1906 | 308 | 0 | 22 | 0 | 0 | 1576 | 0 |
| M15 | volatility_16 | 1906 | 308 | 0 | 352 | 0 | 0 | 1246 | 0 |
| M15 | volatility_4 | 1906 | 308 | 0 | 88 | 0 | 0 | 1510 | 0 |
| M15 | volatility_8 | 1906 | 308 | 0 | 176 | 0 | 0 | 1422 | 0 |
| M5 | breakout_16 | 5718 | 308 | 4945 | 13 | 0 | 6 | 446 | 0 |
| M5 | direction_1 | 5718 | 308 | 0 | 22 | 0 | 0 | 5388 | 0 |
| M5 | direction_16 | 5718 | 308 | 0 | 352 | 0 | 0 | 5058 | 0 |
| M5 | direction_4 | 5718 | 308 | 0 | 88 | 0 | 0 | 5322 | 0 |
| M5 | direction_8 | 5718 | 308 | 0 | 176 | 0 | 0 | 5234 | 0 |
| M5 | long_16 | 5718 | 308 | 0 | 102 | 0 | 0 | 5308 | 0 |
| M5 | minus_one_1 | 5718 | 308 | 0 | 22 | 0 | 0 | 5388 | 0 |
| M5 | minus_one_16 | 5718 | 308 | 0 | 349 | 0 | 0 | 5061 | 0 |
| M5 | minus_one_4 | 5718 | 308 | 0 | 88 | 0 | 0 | 5322 | 0 |
| M5 | minus_one_8 | 5718 | 308 | 0 | 176 | 0 | 0 | 5234 | 0 |
| M5 | plus_one_1 | 5718 | 308 | 0 | 22 | 0 | 0 | 5388 | 0 |
| M5 | plus_one_16 | 5718 | 308 | 0 | 335 | 0 | 0 | 5075 | 0 |
| M5 | plus_one_4 | 5718 | 308 | 0 | 88 | 0 | 0 | 5322 | 0 |
| M5 | plus_one_8 | 5718 | 308 | 0 | 172 | 0 | 0 | 5238 | 0 |
| M5 | resistance_16 | 5718 | 308 | 4844 | 17 | 0 | 3 | 546 | 0 |
| M5 | short_16 | 5718 | 308 | 0 | 122 | 0 | 0 | 5288 | 0 |
| M5 | support_16 | 5718 | 308 | 4767 | 35 | 0 | 24 | 584 | 0 |
| M5 | volatility_1 | 5718 | 308 | 0 | 22 | 0 | 0 | 5388 | 0 |
| M5 | volatility_16 | 5718 | 308 | 0 | 352 | 0 | 0 | 5058 | 0 |
| M5 | volatility_4 | 5718 | 308 | 0 | 88 | 0 | 0 | 5322 | 0 |
| M5 | volatility_8 | 5718 | 308 | 0 | 176 | 0 | 0 | 5234 | 0 |
