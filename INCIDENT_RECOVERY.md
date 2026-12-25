# Incident recovery

1. Record Health, ./status.sh and ./doctor.sh before acting. Export diagnostics privately. Check sample time, clock skew, exporter age, available disk and Docker.
2. On feed loss, keep historical access separate. Inspect the MT5 journal and exporter timestamps. Restore the demo terminal connection. Do not replace missing quotes or issue retrospective forecasts.
3. On database unavailability, recover Docker using the same volume. Check the schema and rerun Start. Existing clients use connection pre-ping and the worker retry paths. See [backup recovery](BACKUP_AND_RESTORE.md) for a damaged database.
4. For a crashed dashboard, allow supervisor backoff or restart the web process. Never kill a PID based only on a port number. If the supervisor itself dies, verify the listener's ownership before relaunch. An orphaned listener is intentionally left untouched.
5. After sleep, inspect the observer gap, issued and rejected counts, last close and issuer pulse. Never edit append-only rows or move deadlines. The supervisor cannot collect while macOS is asleep.

Private data/ops12/events.log rotates at 500000 bytes with four older files. Dashboard search uses recent records in the current file. Existing research ledgers and original observer history are outside this rotation. Check disk consumption manually.
