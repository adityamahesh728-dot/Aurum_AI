# Local conversational routing

Read assistant/query.py for guard and context order, language.py for lexical expansion and answer.py for cited responses. Safety checks precede normalization. Domain phrases and Romanized Hindi aliases map to existing topics. Bounded spelling similarity handles common mistakes. Context supplies the selected topic and timeframe on short follow-ups. Preserve strict replay cutoffs, reject future quotes and ask for clarification on unresolved input. Summaries reserve opposing evidence before truncation.

A finite vocabulary is auditable offline. General stemming risks confusing abbreviations. TF-IDF or a classifier would need separately labelled development data and abstention thresholds. Neither was trained. No inference service. Informal language, coordinated questions and imperative wording still fail. Never interpret a response as an order. See ASSISTANT_ERROR_ANALYSIS.md and ASSISTANT_EVALUATION_V2.md.
