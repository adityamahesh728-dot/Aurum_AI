# Local backup and recovery

Run ./backup.sh for a private timestamped PostgreSQL custom archive under data/backups. Run ./backup.sh --test-restore to also create a random disposable verification database, restore inside a transaction, compare Alembic schema and drop only that database. A JSON sidecar records SHA-256, size, schema and verification status. The archive is decompressed for integrity checking. Partial and failed archives are unsuitable for recovery. No automatic deletion. Settings reminders are optional. Keep several verified generations and copy them to private encrypted offline storage. A backup on the same disk cannot survive disk loss.

## Recovery rehearsal

Use a separate recovery machine or isolated PostgreSQL instance. Compare shasum -a 256 against the matching sidecar before restoring. Use only a trusted archive. On the recovery instance with the project role already present, choose a fresh name. Run these commands from the project root after setting ARCHIVE to a verified local dump path.

```sh
target="recovery_$(date +%s)"
docker compose exec -T postgres createdb -U aurum "$target" &&
docker compose exec -T postgres pg_restore --single-transaction --exit-on-error -U aurum -d "$target" < "$ARCHIVE"
docker compose exec -T postgres psql -U aurum -d "$target" -c 'select version_num from alembic_version'
```

Never restore over aurum. Verify migrations, ledger constraints, checkpoint identity and private files before any deliberate cutover. Keep the old volume intact. Database corruption or failed migration requires a new target and the last matching code version. For Docker failure try reconnecting the same volume first. After app removal or machine replacement recover the local Git history, private .env, MT5 folder, private data directory including research manifests, streams, models and SQLite ledger, and the database independently. The dump covers PostgreSQL only. Do not run two prospective issuers against separate copies. Protected contents remain opaque to the backup workflow and must stay out of analytical exports.
