# AURUM AI cost and external API audit

22 December 2026 · local checkout `a89a8fb` · personal university use on macOS

**No automatic paid service or metered API was identified.** Expected additional application service fees are $0 for the inspected local configuration, assuming continued no-fee demo access, existing hardware and unmetered connectivity. This is a conditional estimate. Electricity, internet overages, storage upgrades, optional subscriptions and account-level billing are outside the evidence available here. Local operation still involves some internet traffic.

## Service inventory

Amounts are incremental vendor fees for the described use. Public links below document terms or products and are separate from application requests.

| Service and purpose | Connection and evidence | Billing risk and expected cost | Free option or safeguard |
|---|---|---|---|
| FastAPI, Vite, React, SSE and worker | Browser on 127.0.0.1 port 5173 proxies /api to 8000. Worker reads Wine files. Local development WebSocket for Vite hot reload. | Local, $0 | Keep loopback binding and local proxy |
| PostgreSQL 16, SQLAlchemy, Alembic, psycopg | Compose named volume, 127.0.0.1 port 5432. Tests default to local SQLite. | Local, $0. A remote database override could incur compute, storage and transfer fees. | Keep DATABASE_URL and AURUM_TEST_URL unset or explicitly local |
| Docker Desktop and Docker Hub | Local engine, postgres:16 image may be pulled on setup. [Desktop terms](https://docs.docker.com/subscription/desktop-license/) cover personal and educational use. | $0 under stated use. Registry limits, paid plans and remote engines are separate risks. | Cache image, use local engine or native PostgreSQL |
| MetaTrader 5, Wine, MetaQuotes-Demo | Terminal handles broker connectivity and historical requests. Five MQL5 programs use local terminal facilities and files. | External, expected $0 conditional on demo terms. Broker entitlements and optional VPS, Market or Signals purchases unverified. | Keep demo access only. Use existing local archives when offline |
| TradingView Lightweight Charts | Bundled npm library renders local candles. Attribution hyperlink to www.tradingview.com in frontend/src/main.tsx. [Library description](https://www.tradingview.com/lightweight-charts/) | $0. No hosted chart subscription, TradingView quote feed or paid API detected. | Retain library and attribution |
| Swagger UI and ReDoc | Opening /docs or /redoc can fetch JS and CSS from cdn.jsdelivr.net and favicon from fastapi.tiangolo.com. ReDoc also references Google Fonts and associated font assets. | Public external resources, $0 expected, third-party browser requests | Use local /openapi.json instead |
| PyPI, npm registry, esbuild and browser tooling | pip setup, npm ci, possible advisory queries and platform binary downloads. Playwright targets installed Chrome on local test ports 5174 and 8001. | Public downloads, $0 expected with default public sources. Private registries could have separate terms. | Reuse installed dependencies and cached public artifacts |
| FastAPI telemetry and diagnostics | Installed opentelemetry-api. No project analytics beacon, telemetry SDK exporter, collector endpoint or hosted logging configuration found. | Local, $0. A future external OTLP collector could charge per event or byte. | Keep local logs and automatic export disabled |
| Local analysis and AI | NumPy, pandas and deterministic rules. No OpenAI API, Anthropic, Gemini, hosted inference, model training or GPU service integration found. | $0 service fees | Retain local CPU calculations |
| AWS, Azure, Google Cloud, managed DB, paid financial feeds and other metered platforms | No integration, provisioning, account-linked free tier or usage-based service found in project code or configuration. | No identified charges. Free trials with billable overages would violate the default policy. | Local disk, local database, demo data |
| Git, GitHub, VS Code, coding assistants | No Git remote, active repository hook or CI workflow found. No editor or assistant launched by startup. | Local workflow $0. Optional extensions, hosted runners, storage and additional AI credits are separate development costs. | Local Git and tests. Use included quotas only |
| ChatGPT Plus and Codex | Existing subscription excluded. [API billing is separate](https://help.openai.com/en/articles/6950777-what-is-chatgpt-plus). [Codex usage options](https://developers.openai.com/codex/pricing/) include additional paid capacity. | No project API calls found. Account spending settings unverified. | Wait for quota resets, avoid extra credits, auto-reload and usage billing |

## Inspection evidence

- Scanned all 54 project Python files including migrations, tests and scripts, parsed imports, and reviewed network, environment and process launch sites. Reviewed frontend sources, HTML, CSS, TypeScript, observation tooling, built asset references, package scripts, Compose, startup and all five mt5/*.mq5 files. Checked for provider clients, URL literals, requests, socket and telemetry calls, secret patterns and trading functions. The password example in DATABASE_SETUP.md generates a random local secret. URLs in scripts/reconcile_demo.py are report citations.
- start.sh conditionally runs npm ci when node_modules is absent, starts PostgreSQL, migrates and runs scripts/start.py. The supervisor probes local HTTP endpoints and manages worker, Uvicorn and Vite. No periodic paid task found. History, Native, Reliability, Technical, Zones and main use local fetch routes. Stream, Technical and Zones use EventSource for /api/stream. No external application WebSocket found.
- Python environment contained 36 locked distributions plus pip. All 55 installed npm package versions matched corresponding lock entries. 119 lock entries referenced registry.npmjs.org. Platform-specific packages need not all be installed. esbuild has a postinstall script. HTTPX is installed, with no direct project import. FastAPI 0.168.3 includes optional OTLP support in fastapi/telemetry/_runtime.py. No FASTAPI_OTEL_AUTO_CONFIGURE or OTEL exporter setting found. An editor-specific Copilot file exporter variable was present, with no project reference.
- Root .env was Git-ignored and mode 0600. Names only were POSTGRES_PASSWORD, BROKER, SYMBOL_SUFFIX, FEED_VERIFIED, BROKER_TZ, SESSION_JSON and MT5_DIR. The local database password is configured. Broker setting matched MetaQuotes-Demo. Other configuration includes DATABASE_URL, AURUM_TEST_URL, ANALYSIS_RULES, ZONE_POLICY and ZONE_VERIFIED_DAYS. No provider key found in project configuration, scanned literals or relevant audit-shell variable names. No secret values printed. See backend/app/storage.py and backend/tests/test_pipeline.py for database overrides.
- AurumExport23.mq5 in the Wine Experts directory matched mt5/AurumExport.mq5 byte for byte. Export, History, Reference and Studies check demo mode. Diagnostic reads terminal information. No MQL5 WebRequest, direct socket, DLL import or order submission found. Source comparison cannot authenticate a loaded compiled binary.

## Passive runtime checks

During two short three-sample process and socket checks around 05:01 UTC, the supervisor, worker, Uvicorn, Vite and observed children showed only loopback network endpoints where sockets were present. The backend and worker connected to local PostgreSQL. Compose reported PostgreSQL running with only 127.0.0.1:5432 published. Container inspection showed five established connections on the PostgreSQL port and only plpgsql installed as a database extension. MT5 terminal64.exe had an established non-loopback TCP connection to port 443. The port alone cannot establish the peer's identity, payload, billing status or precise purpose.

No paid API probes, installs, image pulls, service restarts, trading actions or billing changes were performed. Checks used local metadata, source inspection, passive socket samples, read-only database inspection and public documentation. They cannot exclude short-lived requests, vendor software telemetry, browser extensions, cloud sync of Documents, separate login services, changed launch environments, global credentials, or charges on unrelated accounts. Dependency inspection covered inventories and targeted source checks, without exhaustive binary or transitive code verification.

## Keeping costs bounded

Keep Docker on the local context, check proxy and database targets before changing environments, and avoid cloud-synced storage for growing exports if storage is metered. Review subscriptions, credit purchases and automatic top-ups in the relevant account settings separately. Recheck dependencies, browser requests and runtime sockets after changes to integrations, startup or hosting. The AGENTS.md instruction governs contributors. It cannot enforce spending limits at a provider.

## Phase 4.1 recheck

Application sources and locks remain unchanged from a89a8fb. Rechecked network call sites, configuration names, package counts and sockets. Python and Node showed loopback TCP endpoints, MT5 one non-loopback connection, and Compose published PostgreSQL only on loopback. No new paid integration identified.

**Running AURUM** requires no Codex or ChatGPT session. Estimated incremental service cost is $0 per month under the conditions above, excluding internet and electricity. **Developing with Codex** consumes separate plan allowances. This audit cannot inspect remaining allowance, billing preferences or credit purchases. Stay within existing Plus limits and avoid paid overages.

## Phase 6.5 delta

The unified dashboard reuses local FastAPI, PostgreSQL, SSE, React and the existing open-source chart package. No dependency, external inference endpoint, billing setup or paid integration was added. Development subscription limits and existing cost qualifications still apply.

## Phase 7 delta

The offline pipeline reuses PostgreSQL, Python, Pandas and NumPy. A pre-existing local PyArrow 19.0.0 environment exported Parquet. No new account, subscription, external service or usage-priced inference is required. Local CPU, disk and the existing development subscription remain the user's resources.

## 8.2 addendum

The optional CPU comparison used public Python wheels installed under .venv/advanced82. The running observer, offline training and registry use local files, local compute and the existing local PostgreSQL instance. No new billing integration or metered service was introduced. Expected incremental service fees remain zero under the assumptions above. Downloads require connectivity and local storage.

## Phase 8.3 addendum

SHAP and its additional open-source dependencies were installed as isolated local wheels. No remote explanation, paid service or external inference was added. Optional caffeinate operation can increase power consumption. Existing conditional zero-service-fee assumptions remain.

## Phase 8.4 addendum

The local PostgreSQL ledger, CPU inference, SHAP review, macOS process inspection and optional caffeinate session reuse existing local components. No new paid API, external inference, cloud service, metered database or billing credentials. Expected additional service fees remain zero under the original assumptions. Storage use grows with observations and caffeinate can increase electricity use.

## Phase 9 delta

Strategy rules, SQLite capture, historical validation and screenshots use existing local CPU, storage and browser tooling. No external data request, subscription, API key, model inference or additional dependency was introduced. The optional second preview binds to loopback. Expected incremental service charges are $0 under the original demo and local-use assumptions. Development subscription usage is separate.

## Phase 10 delta

The Backtesting Lab reuses local PostgreSQL, Python, NumPy, React, Chrome and existing chart dependencies. Worker processes, compressed caches, exports and dashboards are local. No new API key, paid integration, metered infrastructure or dependency was added. Expected incremental application service cost remains $0 under existing local demo assumptions. Modeled transaction costs are hypothetical study inputs. CPU time and storage grow with study volume. Development subscription use remains separate.

## Phase 10.1 delta

The offline studies use existing Python and NumPy dependencies, local CPU, private compressed files and loopback report routes. The optional MT5 diagnostic reads symbol and quote properties and writes a terminal-local TSV only. No third-party API, metered service, new dependency, trading action or automatic subscription activation was introduced. Incremental application service cost remains estimated at $0 under the original assumptions. Simulated fees are analytical inputs only. Development tooling is separate.

## Phase 11 incremental review

The new route uses the existing local database, research files, SQLite and browser. The only new HTTP client targets fixed loopback 127.0.0.1 port 11434 with explicit server and browser opt-in. No paid inference, external prompt delivery, telemetry, remote service configuration, extra dependency, model download or subscription activation was added. Estimated incremental application service cost is $0 for this local configuration. Existing electricity, internet, hardware and development subscription usage remain separate. This source review cannot certify unrelated host traffic or a separately installed runtime.

## Phase 12 incremental audit

Existing Docker Desktop and local PostgreSQL tools provide backups. Python, operating-system process metrics, FastAPI static hosting and opt-in local browser notifications provide operations monitoring. No new paid service, inference provider, cloud endpoint, telemetry client, runtime download or dependency was introduced. Estimated incremental application service charges remain $0 under the existing personal-use assumptions. Backups consume local storage and optional awake observation consumes power. Development tooling remains separate.

## Phase 13 incremental review · 24 December 2026

|Component|Connection and purpose|Estimated incremental service cost|Limit|
|---|---|---|---|
|Workspace, changes, local assistant|Existing loopback HTTP, SSE and local PostgreSQL for read-only analysis|$0|Requires local services|
|Journal and screenshots|Browser storage and local files|$0|Local disk use and export privacy|
|Chrome checks and lazy views|Existing Playwright, Chrome and local bundles|$0|Existing installation assumed|

No dependency manifest, external inference, market subscription, cloud endpoint or billing configuration added. Continue using the existing local stack. Estimate excludes hardware, electricity, internet and separate Codex or ChatGPT development usage. This change review cannot verify account billing or unrelated host traffic.

## Phase 14 incremental review · 24 December 2026

Local Python, PostgreSQL, macOS power logs, caffeinate, Chrome, Playwright and browser storage supply the independent audit. The only application connections added by the probes target 127.0.0.1. The prompt bank contains an inert example.invalid string as an adversarial input. The finite parser never retrieves it. No dependency, cloud service, paid provider, model, GPU rental, telemetry or billing credential added. Estimated incremental application service cost is $0. Running awake consumes power and log space. Development subscriptions, existing connectivity and electricity remain separate. No third-party billing verification performed.

## Phase 15 delta

Local standard library arithmetic, lexical matching, browser EventSource and macOS caffeinate. No new dependency, paid endpoint, model download, billing credential or external inference. Expected additional application service charges $0 for these changes. Idle prevention consumes power. Development subscription usage and external account terms remain separate.

Phase 16 uses existing local Chrome, Python standard library retrieval, local transport logs and macOS resource probes. No new metered endpoint or dependency. Expected additional application service cost remains zero for this change.

Phase 17 uses the existing free demo source, existing Python dependencies and local SQLite staging. No new provider, billing details, subscription or paid inference. Expected incremental service charge $0.

## Phase 18 · December 25, 2026

No new dependencies, external providers, billing keys, hosted storage, telemetry or inference services. The new views read same-origin AURUM reports and local PostgreSQL. The optional lens availability check only reads /api/tags at 127.0.0.1 port 11434 when AURUM_LOCAL_LENS is explicitly enabled. It neither downloads a model nor requests a generation. Screenshots use installed Chrome and local disk. Estimated incremental application service charge for this change is zero under the existing local setup. Development subscription usage is separate. This is a change review, not an audit of outside accounts or broker billing.

## Local agent review

Deterministic Python policies, in-process scheduling and existing React controls use the existing local sources. No new dependency, model download, API credential, paid service, cloud inference or telemetry was introduced. Estimated added application service charge is zero. GitHub publication and developer subscription usage are separate from application operation.
