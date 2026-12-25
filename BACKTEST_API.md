# Backtesting Lab · local API

Use /api/backtests on the loopback server. All artifacts stay under ignored data/backtests. The service has no broker actions.

| Method and path | Purpose |
|---|---|
| GET /api/backtests | Latest 40 completed studies and settings |
| POST /api/backtests | Validate JSON and start one background job |
| GET /api/backtests/{id} | Stage and percent |
| POST /api/backtests/{id}/cancel | Cooperative cancellation |
| GET /api/backtests/{id}/report | JSON settings, coverage, results and ledger |
| GET /api/backtests/{id}/csv | Download ledger |
| GET /api/backtests/{id}/trade/{index} | Frozen evidence and candle chart, zero-based |

Example development request

```json
{"frame":"M15","mode":"strict","strategy":"all","side":0,"method":"A","cost":"reference","start":1795392000,"end":1797973200,"hold":8,"delay":0,"pooled":false,"capacity":1,"spread_floor":0.15,"slip":0.02,"fee":0.08}
```

Choose side −1, 0 or 1. Strategy IDs are in /api/strategies/definitions. Methods A through E and cost keys gross, reference, spread, slippage and adverse are supported. The default time interval is the maximum authorized development study. Date fields use UTC seconds. The earliest start is 23 November 2026 00:00 UTC. The last end is 22 December 2026 21:00 UTC. Invalid settings return 422. Unknown IDs return 404. Incomplete reports return 409. Busy or cancelled jobs can be resubmitted. A hard process interruption may leave stale status, so resubmit to reuse valid checkpoints.

From the project root run each command in order to rebuild the complete development study using the configured local archive.

```sh
.venv/bin/python -m scripts.audit10
.venv/bin/python -m scripts.prefix10
.venv/bin/python -m scripts.study10
.venv/bin/python -m scripts.report10
```

The optional prefix comparison needs the original local audit. The study CLI is sequential. Avoid running the manual study alongside a dashboard job. Comparison CSV contains 750 rows per frame including empty cells. The dashboard CSV describes one selected ledger. The JSON and CSV downloads contain private research material.

**Viva — How can a reviewer reproduce the run?** Check the Git revision, engine digest, strategy pin, normalized data hash and request settings, then compare the resulting ledgers independently of wall-clock metadata.
