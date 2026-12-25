# Local PostgreSQL setup

Run from the repository root with the Python 3.12 environment installed as described in README.md. The Phase 1 preview needs no database. For persistent operation use PostgreSQL and the same environment for migrations, FastAPI and the worker.

## Start a new local database

1. Install and start Docker Desktop for Mac with Compose v2. Check `docker info` and `docker compose version`. An existing PostgreSQL server is an alternative.
2. Create a private .env once. This command refuses to overwrite an existing file.

```sh
(umask 077 && .venv/bin/python -c 'import secrets; open(".env","x").write("POSTGRES_PASSWORD="+secrets.token_hex(32)+"\n")')
```

3. For an initial **synthetic-only** walkthrough, append these lines in VS Code. The calendar is fictional. Replace the example before connecting the terminal.

```dotenv
BROKER=AurumFixture
SYMBOL_SUFFIX=
BROKER_TZ=UTC
SESSION_JSON='{"anchor":0,"week":{"0":[[0,1440]]},"exceptions":{}}'
FEED_VERIFIED=0
```

4. Start the service and apply the schema.

```sh
docker compose up -d --wait postgres
.venv/bin/alembic upgrade head
.venv/bin/alembic current
.venv/bin/alembic check
.venv/bin/python -m scripts.seed_fixture
```

5. Start or restart the API and UI as in README. In Market data select Synthetic fixtures, M5 and 2025-02-03 for both dates. Load history. The fixture contains 288 fictional M1 records, yielding 57 complete M5 bars. Its intentionally short coverage demonstrates missing minutes. Replay reveals one bar at a time.

## Configuration and maintenance

Compose binds PostgreSQL 16 to 127.0.0.1 port 5432 with database and role aurum and the aurum_pg named volume. The application constructs the URL from POSTGRES_PASSWORD. For an existing server set DATABASE_URL to a SQLAlchemy postgresql+psycopg URL for a dedicated database with schema privileges. URL-encode credentials. DATABASE_URL takes precedence. Skip Compose for that server. The generated password initializes an empty volume only. Changing .env does not change a running database password.

Use `docker compose stop postgres` to stop or `docker compose start postgres` to resume. Preserve the volume. Back up before upgrades, for example with `docker compose exec -T postgres pg_dump -U aurum -Fc aurum > exports/aurum.dump` after creating the ignored exports directory. Test restoration in a separate database. The first migration's downgrade drops the tables.

Environment variables override the root .env. Restart the worker and backend after changes. Never commit .env, exports or terminal folders. Use one worker, server, suffix and calendar profile per database. If historical timezone or session definitions change, reconcile in a fresh database before replacing the original. Current materialized bars do not reindex themselves.

## Test isolation

Default pytest uses temporary SQLite files. For PostgreSQL, migrate a separate disposable database and pass its URL in AURUM_TEST_URL to pytest. Use only a test database because tests leave randomly named test brokers and diagnostic records. Set AURUM_BROWSER_FIXTURE=1 for npm test only after seeding the fixture in the API database with the example environment. Browser tests manage ports 5173 and 8000. Stop other local development servers first.

## Phase 2.2 native archive

The existing Compose service uses the named PostgreSQL volume and localhost binding. Preserve the private .env and its generated password. For the MetaQuotes-Demo archive use BROKER=MetaQuotes-Demo, an empty SYMBOL_SUFFIX and FEED_VERIFIED=0. Leave BROKER_TZ and SESSION_JSON unset pending verification. Do not use the fixture profile for this database. The separate archive endpoint works without a calendar.

```sh
docker compose up -d --wait postgres
.venv/bin/alembic upgrade head
.venv/bin/alembic check
.venv/bin/python -m scripts.native data/raw/XAUUSD_M1.csv --server MetaQuotes-Demo --symbol XAUUSD --frame M1
```

The command validates the complete native export before staging. Repeating it records another audit event and skips equal bars. Conflicting or non-increasing records stop the transaction. The detailed local Markdown report is data/reports/native_reconciliation.md. It describes the most recent attempt plus the entire retained archive. Inspect batch history at /api/imports.

Only after independent confirmation of the historical profile, set BROKER_TZ and SESSION_JSON and restart the API. For an operator-reviewed promotion, append `--evidence data/verification.json` to the staging command. The private JSON object needs the following fields.

| Key | Required evidence |
|---|---|
| server, sha256 | Exact server and source file SHA-256 from the report |
| zone, sessions | Confirmed IANA name and parsed calendar object matching the environment |
| from, closed_before | Inclusive first and exclusive last boundary in broker YYYY.MM.DD HH:MM:SS. Set closed_before to the final open to exclude the last bar when in doubt. |
| timezone_reference, session_reference, closure_reference | Nonempty references to broker evidence covering the period and finality of the selected rows |

These are manual attestations. The adapter checks profile agreement and date validity, but cannot validate a citation's truth. Use separate windows for different evidence periods. Do not attest to an unverified offset, session or candle. If a re-export shows a changed tail, preserve the original and investigate the conflict before promotion. Only first-seen records belonging to the specified file hash are eligible. Native promotion does not enable live status.

## Phase 2.4 upgrade

Alembic revision 24a001 recomputes spread on existing real MetaQuotes-Demo H4 rows from their closed M1 intervals. It preserves M1 and OHLCV, synthetic history and all other brokers. The downgrade restores the last component spread. Run ./start.sh with the previous worker stopped to avoid mixing aggregation versions. Verify with .venv/bin/python -m scripts.check_demo on the reviewed local installation. No database reset is necessary.

Migration 30a001 extends the minimum M1 spread rule to real MetaQuotes-Demo M5, M15 and H1. Verify using scripts.native_frames after upgrading. Technical studies use in-process caches and require no new database credentials or indicator tables.

Revision 31a001 adds isolated broker-clock backfill_m1 and backfill_batches. Run the [batch procedure](PHASE_3_1.md) after upgrading. No existing rows are rewritten by this revision.

Phase 4 revision 40a001 adds zone_snapshots for user-requested immutable reports. Run the existing ./start.sh to apply migrations. The new table contains compressed market evidence and belongs in private database backups only.
