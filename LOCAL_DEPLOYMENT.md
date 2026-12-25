# AURUM daily startup on macOS

Open Docker Desktop. For fresh quotes, open MetaTrader 5 with the existing demo exporter attached and algorithmic trading disabled. In Finder open the AURUM folder, double-click **Start AURUM.command**, then use http://127.0.0.1:8120/. If macOS asks for confirmation, inspect the script and use Open from Finder. No login item is installed.

On an already configured machine the equivalent is ./start.sh. Add --no-open to skip opening the browser. Use AURUM Status.command, Stop AURUM.command or ./restart.sh. Stop and restart affect the canonical web process only. Collection and PostgreSQL continue. The detached supervisor remains active until logout or machine shutdown. Run Start again after reboot. ./observe.sh optionally holds an idle-sleep assertion while its foreground session is open. Control-C releases it and ends only session-owned children. Never close the lid during an intended observation run.

## New installation

Use Python 3.12 and Node 22.12+ in the project root. Create a new environment only on a new installation.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
(cd frontend && npm ci && npm run build)
```

Follow [database setup](DATABASE_SETUP.md) for private configuration and initial migrations. Follow [MT5 setup](MT5_SETUP.md) for broker, calendar and absolute export folder. Historical use can continue when that directory is temporarily unavailable. Run ./doctor.sh and ./start.sh. The launcher expects the configured local Compose service and matching Alembic head. It does not install packages, pull a new Docker image or automatically migrate an existing database. Private artifacts are absent from Git. A fresh checkout alone cannot reproduce the active prospective experiment. Recover the matching research files before attempting continuity.

Rebuild the frontend after source changes. Use ./restart.sh for web changes. A running supervisor retains the environment and Python code it started with. Schedule supervisor upgrades for a planned observation boundary.
