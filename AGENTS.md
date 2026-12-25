# AURUM AI contributor instructions

- Keep the platform XAUUSD-only and read-only. Never add order submission, broker credentials or execution controls.
- Preserve provenance across all layers. Label generated fixtures. Never represent an upload as verified by schema checks alone. Avoid committing exports, secrets or local environments.
- Keep validation in backend/app/market.py and HTTP concerns in main.py. Write typed Python and strict TypeScript. Document data contracts and user-visible assumptions.
- Use UTC, reject ambiguous input and preserve source order. Never silently fill gaps. For future analytics use availability times, confirmed candles and chronological walk-forward splits. Purge overlapping target windows and fit preprocessing within each training fold.
- Require evidence for decisions and support NO TRADE on missing, stale or conflicting inputs. Defer ML until the data validation gates in ROADMAP.md pass.
- Run the README verification commands after relevant changes. Add regression coverage, maintain dependency locks and update PROGRESS.md with results and limitations. Do not report unmeasured performance.
- For feed changes, run isolated regression tests, preserve the real D1 gate and document the evidence for every change to session or spread handling. Keep terminal captures and monitoring logs outside version control.

## Cost policy

This project must remain zero-additional-cost for personal local development and operation.

Never introduce paid APIs, metered services, cloud infrastructure, paid AI inference, subscriptions or services requiring billing details without explicit user approval.

Prefer open-source libraries and local computing.

Never activate paid services automatically.

Never introduce paid APIs, metered services, paid AI inference, cloud infrastructure or services requiring billing details without explicit user approval.

Prefer local computing, open-source software and zero-additional-cost technologies.
