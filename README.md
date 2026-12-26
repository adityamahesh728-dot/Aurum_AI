# AURUM AI — Explainable XAUUSD Market Intelligence Platform

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB)
![FastAPI](https://img.shields.io/badge/FastAPI-009688)
![React](https://img.shields.io/badge/React-19-087EA4)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1)

AURUM AI is a local, read-only research platform for gold priced in US dollars. It connects market data engineering, chart analysis and prospective model evaluation in one workspace. A central question shapes the design **What evidence was actually available when a decision was made?**

A delayed candle can change a historical chart. AURUM records arrival times so a replay can reconstruct the earlier view. The dashboard separates live quotes, historical evidence and synthetic examples. Missing or stale inputs can block a setup entirely.

![Gold dashboard showing a fictional 288-candle series](docs/images/preview.png)

*The demo uses generated prices. No broker account, database or inference service is needed for this view.*

## Multi-agent analysis

Open **Agent Activity** in the assistant or the trader briefing. A request creates a bounded task graph. Nine deterministic roles use 19 allowlisted, read-only tools. The trace records actual requests, source references, disagreements, failures and verification decisions. This works without a language model, hosted inference or a separate agent service.

```mermaid
flowchart LR
  O[Orchestrator] --> T[Technical]
  O --> S[Structure]
  O --> P[Pattern]
  T & S & P --> G[Strategy]
  O --> M[ML research]
  O --> K[Risk]
  G --> K
  K & M --> C[Critic]
  C -->|bounded revision| O
  C --> W[Report]
```

The planner chooses a subset for each goal. A spread check goes directly to risk. An accuracy question uses authorized research summaries. Market tasks share one timestamped capture. A stale quote blocks current claims. The critic can return an inconsistent finding for up to two revision rounds.

| Quote-only review | Multi-role briefing |
|---|---|
| ![Risk review and event trace on an isolated fixture](docs/images/agent-risk.png) | ![Dependency graph for a briefing without a connected feed](docs/images/agent-graph.png) |

*Chrome captures from a disconnected synthetic test environment. The blocked result demonstrates how the system handles absent live evidence.*

On an [eight-case paired diagnostic](AGENT_EVALUATION.md), the existing assistant completed six cases and the orchestrated implementation completed eight. Both recognized all eight intents. The observed differences involved explicit disagreement reporting and an unavailable quote service. Median controlled processing time increased from 0.91 to 3.38 ms. This small diagnostic does not establish general superiority or trading performance.

Explore the [architecture](MULTI_AGENT_ARCHITECTURE.md), [agent policies](AGENT_POLICIES.md), [tool registry](AGENT_TOOL_REGISTRY.md), [message sequence](INTER_AGENT_COMMUNICATION.md) and [critic tests](CRITIC_AND_VERIFICATION.md).

## Explore the system

| Area | Engineering focus |
|---|---|
| [Data pipeline](DATA_QUALITY.md) | Read-only MT5 exports, native CSV staging, UTC reconciliation, session-aware aggregation and feed health |
| [Technical analysis](TECHNICAL_ANALYSIS.md) | Indicator warm-up, multi-timeframe comparison and separate strict and research modes |
| [Price levels](SUPPORT_RESISTANCE.md) | Swing clustering, volatility-scaled zones, touches and invalidation |
| [Pattern recognition](PATTERN_RECOGNITION.md) | 43 named pattern cases, geometric and candlestick rules, confirmation and failure tracking |
| [Market structure](MARKET_STRUCTURE.md) | Structural breaks, changes of character, liquidity sweeps and imbalance regions |
| [Strategy intelligence](STRATEGY_ENGINE.md) | 15 strategies evaluated in both directions, with satisfied rules, missing requirements and risks |
| [Assistant](AI_ASSISTANT.md) | Deterministic questions and answers grounded in market evidence, chart links and replay context |

## Architecture

```mermaid
flowchart LR
  MT[Read-only MT5 files] --> V[Validation and staging]
  V --> DB[(PostgreSQL)]
  DB --> C[Eligible closed candles]
  C --> A[Indicators, zones and patterns]
  A --> S[Structure and strategy rules]
  C --> M[Feature engineering]
  M --> F[Offline evaluation and shadow forecasts]
  S --> B[Cost-aware backtests]
  S --> API[FastAPI]
  F --> API
  B --> API
  V --> Q[Quote and feed health]
  Q --> API
  D[Synthetic preview] --> API
  API --> UI[React and TypeScript]
```

The preview has a separate data path. It cannot establish broker connectivity. The optional database workflow reports expected bars, missing minutes and gaps that need review.

![Synthetic database fixture with a visible coverage shortfall](docs/images/history.png)

## Research methodology

**Prediction.** The [prospective protocol](PROSPECTIVE_EXPERIMENT.md) uses completed M15 observations and a four-bar horizon. An hour-ahead gross return above 0.05% is UP, below −0.05% is DOWN and the interval between them is NEUTRAL. A missing path cannot be scored as a normal outcome.

**Evaluation.** Chronological splits and feature availability checks separate training from later observations. The [model comparison](MODEL_COMPARISON.md) covers linear and tree-based approaches. [Calibration](PROBABILITY_CALIBRATION.md) and [SHAP explanations](EXPLAINABLE_AI.md) address different questions about reliability and feature contributions. Shadow forecasts are recorded before outcomes arrive. Multiple model outputs at one timestamp share a forecast origin.

**Strategy validation.** A rule score measures alignment with conditions. It is not a probability of profit. The [backtester](BACKTEST_ENGINE.md) models spread, slippage and transaction costs. [Robustness analysis](STRATEGY_ROBUSTNESS.md) examines parameter sensitivity and uncertainty. Simulated outcomes depend on the chosen execution assumptions.

## Run the synthetic demo

Use Python 3.12, Node.js 22.12 or newer, npm and Git. The commands below use a macOS or POSIX shell.

```sh
git clone https://github.com/adityamahesh728-dot/Aurum_AI.git
cd Aurum_AI
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In a second terminal, from the cloned repository root, run

```sh
cd frontend
npm ci
npm run dev
```

Open [the synthetic preview](http://127.0.0.1:5173/#preview). Check the **Synthetic demo** label, zoom the chart and inspect individual candles. **Load demo** restores the generated series. The main overview may report unavailable data until a verified source is configured.

For persistent storage and the second screenshot's fixture, follow [PostgreSQL setup](DATABASE_SETUP.md). For a demo terminal, see [MT5 setup](MT5_SETUP.md). Keep local configuration private. Never enter broker credentials into the backend. The [deployment guide](LOCAL_DEPLOYMENT.md) describes the separate configured production workflow.

## Verification

The isolated publication build passed TypeScript checking and Vite compilation. The Python suite recorded **751 passed, one skipped and one expected failure** using the existing Python 3.12 research environment. The skipped check requires private prospective artifacts. **27 Chrome tests passed** with isolated fixtures. These results measure software behavior, not market performance.

After installing the frontend packages, build before testing the production entry point. Install Google Chrome for the Playwright suite.

```sh
(cd frontend && npm run build && npm test)
BROKER=AurumFixture sh scripts/run83.sh -m pytest -q -rs
```

The full research suite uses additional scientific packages. See [advanced dependencies](ADVANCED_MODELS.md) and [explanation dependencies](EXPLAINABLE_AI.md) for isolated installation. No model training is required to run the preview.

## Repository map

| Path | Contents |
|---|---|
| [backend/app](backend/app) | FastAPI, storage, analytics, assistant and research modules |
| [backend/tests](backend/tests) | Unit, integration and numerical regression tests |
| [frontend](frontend) | React workspace, chart components and browser tests |
| [migrations](migrations) | Alembic schema history |
| [mt5](mt5) | Read-only MQL5 exporters and diagnostics |
| [scripts](scripts) | Fixture generation, research tools and local service management |
| [compose.yaml](compose.yaml) | Local PostgreSQL configuration |

## Limitations and next steps

Broker datasets, protected observations, trained model binaries, private ledgers and personal notes are intentionally absent. Historical research reports describe prior local runs. Reproducing those numbers requires independently authorized data and compatible configurations. Some local report links in engineering notes refer to excluded artifacts.

No validated predictive advantage or guaranteed profitability is claimed. The application does not submit orders. Priorities for further evaluation include wider independently verified history, more market reopening observations and improved prospective coverage across regimes.

Charts use [TradingView Lightweight Charts™](https://www.tradingview.com/), Copyright (c) 2026 TradingView, Inc., licensed under [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0).
