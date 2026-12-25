# Troubleshooting

|Symptom|Action|
|---|---|
|No browser after Start|Run ./doctor.sh, then ./start.sh --no-open and visit http://127.0.0.1:8120/. Check the build and executable permissions.|
|Port occupied|Inspect lsof -nPiTCP:8120 -sTCP:LISTEN. Stop only a verified owned web process through Stop.|
|Database unavailable|Check Docker Desktop and docker compose ps. Preserve the volume. Review [recovery](BACKUP_AND_RESTORE.md) before migrating.|
|Exporter missing or stale|Check MT5_DIR, quote.csv modification time, terminal connection and file permissions. Leave Algo Trading off.|
|Unverified broker snapshot|Check the latest costs101 TSV against the original diagnostic. A different profile or clock offset requires review. Do not edit values to make validation pass.|
|Missed opportunity|Inspect power logs and stage timing. For an intentional foreground observation window use ./observe.sh. No catch-up predictions.|
|Old sample|Check ./status.sh and disk space. A stale sampler is UNKNOWN. Do not use its last successful observation as current.|
|Notifications absent|Open Health or Settings and opt in. Check browser permission, acknowledgement and cooldown.|
|Unavailable research|Check local artifacts and frozen fingerprint. Never substitute synthetic data or retrain to fix a deployment issue.|
