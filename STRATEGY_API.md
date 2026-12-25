# Local strategy API

| Request | Result |
|---|---|
| GET /api/strategies/definitions | S9.1 settings and all 15 frozen rule specifications |
| GET /api/strategies?frame=M5&mode=strict&as_of=1797957300 | Point-in-time comparison with no append |
| POST /api/strategies/observe?frame=M5&mode=strict&as_of=1797957300 | Recalculate server-side and append one local research observation |

Choose M1, M5, M15 (default), H1 or H4. Mode is strict by default or research. Omit as_of for current quality. UTC epoch seconds only. Future and protected cutoffs return 422, storage errors may return 503. POST accepts no client features or prices. Start with the earliest intended replay observation. A later save prevents inserting older panels into that stream. Conflicting or reverse saves return 409. A missing source close creates no observation.

The envelope contains stream, version, symbol, broker, frame, mode, analysis UTC, source close identifiers, selected stamp, fingerprint, quality, warnings, regime, original technical classification, signed values, levels, chart bars, briefing, eligible count and competing flag. Rows have rule ID and version, family, signed direction, status, grouped evidence, mandatory and optional checks, component points, contradictions, risk gates, trigger, reference, boundary, invalidation, horizon, spread, target method and conditional scenario. source identifiers use broker, symbol, frame and close time. SHA-256 covers stream, definitions, inputs, study window, matrix and levels.

The append-only record includes the local availability clock, first observation, confirmation, expiry, invalidation and setup ID. The API lists up to 32 recent timeline entries through the requested clock. Snapshot rows describe current rule alignment. The timeline tracks recorded episodes. Neither returns prospective probabilities.

**Viva — Why recalculate when saving?** The browser cannot submit arbitrary confirmations. Changed source evidence on the same clock must be reviewed separately.
