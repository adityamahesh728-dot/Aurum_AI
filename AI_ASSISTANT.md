# AURUM AI Assistant

Choose **Ask AURUM** in Intelligence, Strategies, Backtesting, Robustness or Lab. Use the regular local stack after restarting it at a suitable maintenance window. With the existing PostgreSQL and worker running you can instead run these in separate terminals without touching the collector.

```sh
.venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8012
cd frontend && npm run dev -- --config vite.assistant.local.ts
```

Open http://127.0.0.1:5182/#assistant. Try “Market briefing”, “M15 structure”, “What about M5?”, “Nearest resistance”, then “Has price tested it before?”. A zone outside the refreshed ladder becomes unavailable. Click a bracketed source, inspect precision and timing, or project an available level onto the latest answer's closed candle chart. Advanced expands evidence. Responses are snapshots. Ask again to refresh.

Use the UTC picker for replay. Changing the clock or continuity clears the active conversation. A date alone means midnight UTC. Strict is the default. Research can cross the previously documented midnight discrepancy. Neither opens D1 or the protected interval. Replay reconstructs observations using today's rules and available records. It cannot prove what code was running then. Switch to Current for an explicitly separate historical study, e.g. “M5 trailing stop” or “Trend pullback strategy performance”.

Read conflicts and limitations before interpreting directional labels. All studies are exploratory and fills are modeled. Rule scores measure alignment. Price movements do not translate directly to account returns. No news, execution, account access or personalized trade recommendations.

### MT5 diagnostic
No cost TSV was found. The reviewed script reads server identity, symbol properties, sessions and the current quote and writes a new local file. It contains no trading calls. Installation and compilation were blocked by automatic approval review. In MT5 use File → Open Data Folder → MQL5 → Scripts. Copy mt5/AurumCosts101.mq5 without replacing another file. Open it in MetaEditor, press F7 (Fn+F7 if needed), verify zero errors, refresh Navigator → Scripts, then run once on connected MetaQuotes-Demo XAUUSD M1 with Algo Trading off. Look under MQL5/Files/Aurum for costs101_*.tsv. A current snapshot cannot certify historical fills or commissions.

### Troubleshooting
If no data appears, check ./status.sh, the selected UTC time and the PostgreSQL migrations. Recent backfills are invisible before ingestion. A 503 indicates unverified evidence or unavailable services. Retry once after a tick boundary. Use strict mode for faster calculation. See [validation](ASSISTANT_VALIDATION.md).
