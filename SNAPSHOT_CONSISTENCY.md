# Shared snapshot checks

A sorted JSON projection of schema, frame, mode, as_of, status, latest, matrix, levels, quote, warnings, scenarios and alignment yields a 96-bit SHA-256 prefix under XAUUSD.15. Pagination is excluded. This identifies common content, not an immutable full database snapshot. Compare only identical clocks and modes. The trader view checks historical evidence identity. Journal entries retain the ID on capture. Older notes may lack it. Independently refreshed live alerts can advance.

scripts.consistency15 compared strict XAUUSD M15 at epoch 1798044420. Workspace and assistant agreed on XAUUSD.15.e732f17532deef697077766b. Closed price, trend, ATR, pattern lifecycle, structural direction, levels, scenario and conflict checks and 30 rules agreed in the exercised projections. Chrome fixture tests check journal history and replay isolation. No claim of exhaustive equivalence across all cutoffs, live races or user journal entries.
