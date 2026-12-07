# QUANTFORGE AI

**Engineering Intelligence for Quantitative Markets.**

QUANTFORGE AI is a modular, open-source framework for quantitative finance research, market
simulation, strategy evaluation, and risk analysis. It is not a stock prediction product. Initial
operation is limited to research and paper-trading simulation; the project does not connect to
brokerage accounts or execute real-money trades. No model or strategy can be assumed to predict
future prices reliably.

## Architecture plan

The system is organized around typed market events. Data adapters and synthetic generators feed
an event engine; independent strategy, execution, and risk components consume those events. The
backtester replays data chronologically and records portfolio state and costs. An API can expose
research results to the dashboard without placing execution authority in the frontend.

```mermaid
flowchart LR
  Data[Historical or synthetic data] --> Core[Typed events and engine]
  Core --> Quant[Quantitative analytics]
  Core --> Strategy[Strategy plugins]
  Strategy --> Risk[Independent risk checks]
  Risk --> Sim[Paper execution simulator]
  Sim --> Backtest[Chronological backtesting]
  Backtest --> API[Research API]
  API --> UI[Dashboard]
```

## Current implementation

The initial research framework is implemented across the planned milestones: market data loading
and simulation; indicators and risk statistics; strategy plugins; execution and chronological
backtesting; risk gates; leakage-aware ML utilities; FastAPI endpoints; a React/TypeScript dashboard;
and methodology documentation. See [Architecture](docs/ARCHITECTURE.md) and the detailed guides in
[`docs/`](docs/).

The included dataset is seeded synthetic data. The dashboard reports that source explicitly and
does not present fabricated live prices. Model training is an optional experiment utility and does
not establish reliable future price prediction. The dashboard also accepts a local OHLCV CSV for
model comparison or strategy replay; uploaded rows are validated and used only for that run.

## Try the interactive website

Run the API and dashboard as shown below, then open `http://127.0.0.1:5173`.
Configure Google sign-in first using [docs/LOGIN.md](docs/LOGIN.md); the entry screen and login screen
are separate, and research endpoints require a verified session.

- **Depth of market:** submit market/limit orders and watch fills and resting depth change in the
  in-memory exchange.
- **AI Research Lab:** choose seeded data or upload an OHLCV CSV; train Random Forest and boosted
  tree classifiers on earlier rows, compare the later holdout against a train-only baseline, and
  save the experiment to the local run ledger.
- **Backtester:** choose strategy, starting cash, and dataset; inspect next-bar fills, fees, equity,
  and drawdown.

## Installation

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
uvicorn quantforge.api.main:app --reload
```

In another terminal: `cd frontend; npm install; npm run dev`. See
[Installation](docs/INSTALLATION.md) for PowerShell, Docker, and optional ML/data dependencies.

## Quick start

```python
from datetime import datetime, timezone
from quantforge.core import EventEngine, MarketEvent

engine = EventEngine()
engine.event_bus.subscribe("note", lambda event: print(event.payload))
engine.submit(MarketEvent("note", datetime.now(timezone.utc), {"mode": "research"}))
engine.run()
```

## Development

Run `python -m pytest`. API route details are at [docs/API.md](docs/API.md); backtest and risk
assumptions are described in their methodology guides. See [CONTRIBUTING.md](CONTRIBUTING.md) and
[CHANGELOG.md](CHANGELOG.md).
