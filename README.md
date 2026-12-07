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

### Milestones

1. **Foundation and data models (current):** immutable OHLCV bars, ticks, quotes, orders, validated
   configuration, event bus, and bounded FIFO engine.
2. Market data loading, synthetic stream generation, events, and price-time order book.
3. Quantitative indicators, return statistics, volatility, covariance, and risk metrics.
4. Strategy protocol and independently testable example strategies.
5. Simulated fills, costs, portfolio accounting, and chronological backtesting.
6. Independent exposure, position, volatility, and drawdown risk controls.
7. Leakage-aware AI research and time-ordered evaluation.
8. FastAPI research endpoints.
9. React, TypeScript, Tailwind, and Plotly research dashboard.
10. Integration, reproducibility, documentation, and measured optimization.

Each milestone should be reviewed and committed before moving on. Benchmark claims require
reproducible measurements. Historical data introduces survivorship and quality concerns that must
be documented by each adapter and evaluation.

## Phase 1 status

Implemented in this repository: `Tick`, `Bar`, `Quote`, `Order`, and `MarketEvent` models with
timezone and value validation; research/paper configuration; deterministic event dispatch; and a
bounded FIFO event engine. The code uses only the Python standard library at runtime. Numerical,
ML, API, and frontend dependencies are deferred to their relevant phases.

## Installation

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
```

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

Run `python -m pytest`. See [CONTRIBUTING.md](CONTRIBUTING.md) and [CHANGELOG.md](CHANGELOG.md).
Additional design documents will be added alongside implementation of each phase.
