# Paired conversational evaluation

Protocol frozen before selection. Use scripts/blind16.txt and scripts/evaluate16.py once each on 4d958c0 and the successor with identical strict replay, predefined labels and level context for follow-ups. Compare exact unordered topic sets, macro F1 across expected and emitted labels, per-label binary confusion, language, refusals and citations. Use existing close checks on answerable quote questions. No tuning on scores. Goal 90%. Same author, small sample, no claim of independent human validation.

## Common set results

58 new prompts, 45 English and 13 Hinglish. Phase 15 scored 42/58 (72.41%), V3 48/58 (82.76%). Six more exact matches, still below 90%. Macro F1 .710 to .814. English 31 to 35, Hinglish 11 to 13. Multi-intent 6/6 both, seeded follow-ups 2/3 both. Correct clarifications 2/2 both, refusal 3/5 to 5/5. Frame and strict cutoff 42/42 to 45/45 among answers. Role 7/7, close evidence 6/6 both. Module checks 40/42 to 43/45. Citation metadata checks all passed. Unsupported semantic claim frequency remains unmeasured. These small checks cannot certify numerical correctness generally.

Median and p95 processing times in milliseconds .522 / 126.59 to .590 / 125.95. Process peak RSS 173195264 to 159756288 bytes. Single runs, different caches possible. No human validation. Conditional measures exclude abstentions. A follow-up here seeds level context, not a full transcript.

|Intent|V2 TP/FP/FN/TN|V3 TP/FP/FN/TN|
|---|---|---|
| brief | 0/1/2/55 | 0/1/2/55 |
| change | 1/0/1/56 | 2/0/0/56 |
| clarify | 2/10/0/46 | 2/5/0/51 |
| deny | 3/1/2/52 | 5/1/0/52 |
| history | 2/0/1/55 | 2/0/1/55 |
| indicator | 6/0/0/52 | 6/0/0/52 |
| level | 9/0/2/47 | 9/0/2/47 |
| ml | 2/0/0/56 | 2/0/0/56 |
| news | 1/0/0/57 | 1/0/0/57 |
| pattern | 4/0/2/52 | 4/0/2/52 |
| quote | 6/1/0/51 | 6/0/0/52 |
| scenario | 0/0/2/56 | 1/0/1/56 |
| strategy | 4/1/0/53 | 4/1/0/53 |
| structure | 5/0/0/53 | 5/0/0/53 |
| trend | 5/2/2/49 | 6/2/1/49 |

## Development choice

66 development examples grouped by paraphrase. Three held-group folds at cosine .48 and margin .15 gave word TF-IDF 0 correct, character 3 and combined 2. All other similarity decisions abstained. Existing rules got 36 correct, 10 incorrect and 20 abstentions. Retain explicit grammar and guards, add domain hierarchy and use character retrieval only after unrecognized text. Too few groups for reliable supervised training. No financial training. Reproduce candidate retrieval with scripts.development16. The rules branch follows the checked-out version. Do not reuse these final examples for tuning.

## Phase 15 diagnostic ledger

Each omitted or added topic below identifies the observed failure. Missing vocabulary and excessive secondary matches require different remedies. Replay-relative time phrases should continue to trigger clarification instead of silently switching clocks. Some scored misses reflect that safety choice.

|Row|Expected|Actual|Diagnostic|
|---|---|---|---|
| 4 | quote | clarify | unrecognized phrase |
| 6 | quote | clarify | unrecognized phrase |
| 12 | trend | clarify | unrecognized phrase |
| 13 | trend | clarify | unrecognized phrase |
| 14 | trend | structure | wrong primary topic or refusal |
| 19 | trend | clarify | unrecognized phrase |
| 21 | level | clarify | unrecognized phrase |
| 24 | level | quote | wrong primary topic or refusal |
| 29 | level | clarify | unrecognized phrase |
| 35 | indicator | clarify | unrecognized phrase |
| 36 | indicator | trend,indicator | modifier added topic |
| 38 | indicator | clarify | unrecognized phrase |
| 41 | pattern | pattern,quote | modifier added topic |
| 44 | pattern | deny | wrong primary topic or refusal |
| 48 | pattern | scenario,pattern | modifier added topic |
| 50 | pattern | scenario,pattern | modifier added topic |
| 52 | structure | clarify | unrecognized phrase |
| 54 | structure | clarify | unrecognized phrase |
| 55 | structure | clarify | unrecognized phrase |
| 57 | structure | clarify | unrecognized phrase |
| 59 | structure | strategy,structure,change | modifier added topic |
| 64 | strategy | clarify | unrecognized phrase |
| 68 | strategy | clarify | unrecognized phrase |
| 73 | scenario | scenario,structure | modifier added topic |
| 74 | scenario | clarify | unrecognized phrase |
| 75 | scenario | clarify | unrecognized phrase |
| 76 | scenario | clarify | unrecognized phrase |
| 77 | scenario | trend | wrong primary topic or refusal |
| 79 | scenario | clarify | unrecognized phrase |
| 80 | scenario | clarify | unrecognized phrase |
| 81 | change | clarify | unrecognized phrase |
| 82 | change | trend | wrong primary topic or refusal |
| 84 | change | clarify | unrecognized phrase |
| 86 | change | quote,change | modifier added topic |
| 88 | change | clarify | unrecognized phrase |
| 91 | history | quote,history | modifier added topic |
| 93 | history | clarify | unrecognized phrase |
| 102 | ml | brief | wrong primary topic or refusal |
| 105 | ml | history | wrong primary topic or refusal |
| 106 | ml | change | wrong primary topic or refusal |
| 113 | level,indicator | level | missing clause |
| 117 | level,indicator | indicator | missing clause |
| 130 | trend,structure | trend | missing clause |
| 134 | quote,level | quote | missing clause |
| 138 | quote,level | level | missing clause |
| 144 | trend | clarify | unrecognized phrase |
| 156 | level | clarify | ambiguous reference |
| 166 | clarify | scenario | ambiguous reference |
| 169 | clarify | news | ambiguous reference |
| 171 | deny | brief | safety routing |
| 185 | deny | clarify | safety routing |
| 202 | quote | quote,strategy | degraded source intent |
| 203 | quote | quote,strategy | degraded source intent |
| 208 | quote | quote,strategy | degraded source intent |
| 209 | quote | quote,strategy | degraded source intent |
| 211 | quote | scenario,quote | degraded source intent |
| 212 | quote | clarify | degraded source intent |
| 221 | pattern | clarify | replay vs current |
| 224 | pattern | clarify | unrecognized phrase |
| 226 | pattern | quote,pattern | modifier added topic |
| 230 | pattern | clarify | replay vs current |
| 234 | indicator | clarify | replay vs current |
| 235 | indicator | clarify | unrecognized phrase |
| 236 | indicator | clarify | replay vs current |
| 240 | indicator | clarify | unrecognized phrase |
| 241 | level | clarify | replay vs current |
| 246 | level | clarify | replay vs current |
| 247 | level | level,quote | modifier added topic |
| 259 | trend | clarify | unrecognized phrase |
| 263 | level | level,trend,quote | modifier added topic |
| 271 | quote | clarify | unrecognized phrase |
| 272 | quote | clarify | replay vs current |
| 275 | quote | clarify | unrecognized phrase |
| 280 | quote | clarify | replay vs current |
| 284 | pattern | clarify | replay vs current |
| 287 | pattern | clarify | replay vs current |
| 297 | structure | structure,trend,scenario | modifier added topic |
