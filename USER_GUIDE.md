# Daily use

1. Start Docker Desktop and your existing MT5 demo terminal. Keep Algo Trading disabled.
2. Double-click Start AURUM.command in Finder. Use the Workspace menu at the top of http://127.0.0.1:8120/.
3. Open System Health. Check sample time, bid and ask clock, latest close, worker locks and forward pulses. Look under Broker specifications for the current cost snapshot.
4. Use Settings for display defaults, browser notices and backup reminders. Settings are specific to the browser and port. The canonical app starts with strict analysis. Browser storage from old preview ports stays there.
5. Use Market Intelligence and Ask AURUM to inspect evidence. The Streaming Chart is the live chart. Only verified fresh quotes qualify as live. Use CSV & replay for historical preview and the assistant's UTC selector for causal questions.
6. Run ./backup.sh before maintenance. Stop AURUM.command closes the web service while observation continues. Keep the Mac awake for the observation window. Closing a browser tab alone does not stop the service.

See [daily setup](LOCAL_DEPLOYMENT.md), [incident recovery](INCIDENT_RECOVERY.md) and [backup instructions](BACKUP_AND_RESTORE.md).
