# Shadow inference and research boundaries

S8.4.1 activated at 2026-12-23 04:22:35.684877 UTC, recorded by PostgreSQL. Protocol SHA-256 cce9a31e4363199ecd2581da49f6973c5071c8677a5e0105395eda4c72d76c48. See [frozen rules](PROSPECTIVE_EXPERIMENT.md). This is the first prospective shadow protocol. The earlier feature-only observations stay separate and no prior forecasts were invented.

## Candidate construction

The old artifacts contain fold-specific histories. We performed one explicit final fit under the new research authorization using the previously approved 18 strict X7.1 sequences. The 1,249 observation clocks run from 2026-11-23 02:45 through 2026-12-16 20:00 UTC. Class counts are 532 UP, 540 DOWN, 177 NEUTRAL. No reserved recent rows, staged or synthetic labels, July–September holdout or prospective samples entered the final fit.

| ID | Frozen computation |
|---|---|
| frequency | Counts divided by 1,249, in UP / DOWN / NEUTRAL order |
| LR | Original compact 26-input D, multinomial logistic C=0.1 |
| Extra-E | Extra Trees on pattern count, quality and bias |
| Extra-G | Extra Trees on compact G |
| RF-G | Random Forest on compact G |
| RF-T | Same forest with development out-of-fold temperature 1.196415879 |

All choices preceded activation. The tree configurations are the fixed 80-tree, depth-four, minimum-leaf-25 models with square-root feature sampling and seed 81. The supervised fit preserves the exact training transformations. Optional missing values use training medians with trained flags. Raw analytical evidence stays missing. The temperature was estimated from 630 earlier expanding out-of-fold development predictions. The transfer to a larger refit is experimental. Applying softmax(log(p)/T) renormalizes scores. A T above one flattens the output. The historical LR implementation, group definitions and class labels remain unchanged.

The private fit manifest fingerprint is 54ef83385c06d7f8958923a526fa68bd4c5022588ca0c352094473c334717984. Do not edit frozen sources, protocol, collector header, code or packages in place. Use separate future experiment IDs. The one-shot builder refuses an existing fit. No startup script calls fitting or activation. Do not substitute untrusted pickle files. The issuer verifies the manifest, estimator bytes and preprocessing digest. The API never loads estimators.

## Issuance

The issuer reads the eligible immutable capture and replays its exact strict contiguous database prefix through the original feature code, matching feature values, event times, source and ingestion clocks. Extra Trees inputs include active pattern evidence. Recent BOS requires matching break and BOS clocks within one hour. Strict eligibility requires the original core. Discontinuities restart initialization. Live tick data are freshness checks only. Forecasts use the latest completed source close. PostgreSQL records the issuance clock and enforces a 120-second limit. All six probabilities are written together. Any excluded origin has a reason and no fabricated output. An integrity failure or changed protocol must be investigated before resuming.

A separate review worker never supplies outcomes to explanation functions. It verifies original IDs, fingerprints and probability parity, then checks additive reconstruction. LR uses linear logit SHAP. Raw trees use probability Tree SHAP. RF-T uses approximate probability permutation SHAP with eight training-only background rows. The frequency baseline has constant output and zero feature effects. The Lab offers evidence after the horizon and terminal outcome status. An explanation concerns the model's associations only.

## R84.1 diagnostic

The original rank requirement is 20 observations for Bollinger width plus 49 more for its 50-value trailing rank. R84.1 needs initialized RSI14, ATR14, one-bar return, range/ATR, EMA9 slope, EMA9 distance and DI spread. It can begin after 15 contiguous bars when all are present. No unsupported input is imputed. Range/ATR ≥2 means expansion. Otherwise ADX below 20 with range/ATR ≤1 means range when ADX is available. Strictly aligned slope, distance and DI signs mean upward or downward. Remaining complete rows are uncertain. This diagnostic never alters model inputs or gates.

On 1,573 development M15 bars the original classified 219 (13.92%), with 1,224 insufficient and 130 uncertain. R84.1 classified 1,104 (70.18%), with 252 insufficient and 217 uncertain. The original switched 11 times per 187 adjacent classified pairs (5.88%). R84.1 switched 202 times per 990 (20.40%). These pairs have different denominators. Greater coverage came with more switching. No outcome optimization was performed.

**Viva — Why record both close and issuance?** For a 10:00 close and 10:00:05 issuance, the model has five seconds of latency and slightly less than one hour to the target. Execution at the prior close cannot be inferred.
