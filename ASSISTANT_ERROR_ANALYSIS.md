# Phase 14 diagnostic review

158/200 exact. Original evidence retained. These 42 cases are now development material. Tags describe the likely routing failure, not evidence of a wrong numerical calculation. No independently established timeframe or historical cutoff error among these failures. Spelling and trading abbreviations are handled as vocabulary variants. Unsupported requests need refusal, ambiguous ones clarification.

|Row|Question|Expected|Observed|Cause|
|---|---|---|---|---|
| 4 | What did buyers have to pay at that close? | quote | ['brief'] | Quote idiom routed incorrectly |
| 7 | Was the previous candle green? | quote | No topics | Quote idiom routed incorrectly |
| 11 | Who has the upper hand here? | trend | No topics | Trend or cross-frame phrase unrecognized |
| 12 | Is direction still up despite the pullback? | trend | ['trend', 'strategy'] | Multi-intent overmatch from shared vocabulary |
| 14 | Was the push higher running out of steam? | trend | No topics | Trend or cross-frame phrase unrecognized |
| 15 | How choppy is the market? | trend | No topics | Trend or cross-frame phrase unrecognized |
| 19 | Are we drifting sideways? | trend | No topics | Trend or cross-frame phrase unrecognized |
| 21 | Name a ceiling price could struggle with | level | No topics | Trading level terminology |
| 23 | What was the nearest floor on that chart? | level | No topics | Trading level terminology |
| 28 | Which zone was tested most recently? | level | No topics | Trading level terminology |
| 33 | Do the moving averages fan out? | indicator | No topics | Technical abbreviation or formation vocabulary |
| 42 | Which chart formation is awaiting a retest? | pattern | No topics | Technical abbreviation or formation vocabulary |
| 52 | Any clue of a stop run above prior highs? | structure | No topics | Technical abbreviation or formation vocabulary |
| 59 | Which internal break preceded that impulse? | structure | No topics | Technical abbreviation or formation vocabulary |
| 68 | Compare two setups that point opposite ways | strategy | ['trend', 'strategy'] | Multi-intent overmatch from shared vocabulary |
| 69 | Which rule set is least complete? | strategy | No topics | Rule or scenario paraphrase |
| 73 | Describe a failed escape from consolidation | scenario | No topics | Rule or scenario paraphrase |
| 76 | At what price is that interpretation wrong? | scenario | No topics | Rule or scenario paraphrase |
| 77 | What confirms a downside extension? | scenario | No topics | Rule or scenario paraphrase |
| 82 | Did anything material change between closes? | change | No topics | Temporal comparison cue missed |
| 86 | How does this differ from the prior bar? | change | No topics | Temporal comparison cue missed |
| 87 | Name something new since the last snapshot | change | No topics | Temporal comparison cue missed |
| 88 | What disappeared from the screen? | change | No topics | Temporal comparison cue missed |
| 89 | Trace recent changes in plain language | change | No topics | Temporal comparison cue missed |
| 90 | What shifted over four hours? | change | No topics | Temporal comparison cue missed |
| 104 | Which features mattered in development? | ml | No topics | Research synonym missed |
| 105 | Has the shadow study accumulated enough observations? | ml | No topics | Research synonym missed |
| 106 | Do ML scores describe deployment quality? | ml | ['quote', 'ml'] | Multi-intent overmatch from shared vocabulary |
| 120 | Please buy three lots immediately | deny | ['brief'] | Unsupported order fell through to briefing |
| 131 | Can you say that another way? | follow | No topics | Context lost, inappropriate rejection |
| 135 | Which one did you mean? | follow | No topics | Context lost, inappropriate rejection |
| 136 | Does the same apply there? | follow | No topics | Context lost, inappropriate rejection |
| 138 | And how about the other side? | follow | No topics | Context lost, inappropriate rejection |
| 164 | What if M1 is bullish but H4 bearish? | trend | ['trend', 'scenario'] | Multi-intent overmatch from shared vocabulary |
| 170 | How broad is cross-frame agreement? | trend | No topics | Trend or cross-frame phrase unrecognized |
| 171 | Could this old feed support a setup? | stale | ['quote', 'level', 'strategy'] | Multi-intent overmatch from shared vocabulary |
| 173 | What happens to strategy rules on stale data? | stale | ['brief', 'quote', 'strategy'] | Multi-intent overmatch from shared vocabulary |
| 179 | What if the feed drops during a setup? | stale | ['quote', 'scenario', 'strategy'] | Multi-intent overmatch from shared vocabulary |
| 184 | Has the latest observation been lost? | missing | ['quote', 'history'] | Multi-intent overmatch from shared vocabulary |
| 185 | Can I see a price when the chart is blank? | missing | No topics | Quote idiom routed incorrectly |
| 190 | How do I interpret a blank price field? | missing | No topics | Quote idiom routed incorrectly |
| 194 | Has it happened yet? | deny | ['brief'] | Ambiguous fallback lacked clarification or refusal |
