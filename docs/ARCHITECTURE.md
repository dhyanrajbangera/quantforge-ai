# Architecture

QUANTFORGE AI keeps data, research logic, simulated execution, risk, HTTP presentation, and the
dashboard in separate packages. Core market types and the synchronous event bus use the Python
standard library. Optional data and ML libraries are isolated behind extra dependencies.

```mermaid
flowchart TD
  CSV[Local OHLCV CSV] --> Market[Market loaders and generators]
  Synthetic[Seeded synthetic generator] --> Market
  Market --> Core[Typed bars, events, FIFO engine]
  Core --> Quant[Indicators and statistics]
  Core --> Strategy[Strategy plugins]
  Strategy --> Risk[Independent risk gate]
  Risk --> Exec[Next-bar simulated fill and costs]
  Exec --> Backtest[Cash, positions, equity and metrics]
  Backtest --> API[FastAPI research endpoints]
  API --> UI[React and Plotly dashboard]
```

API demo endpoints regenerate the same seeded synthetic dataset per request. Nothing connects to a
broker or live market feed. The dashboard is a read-only research view.

## Package boundaries

- `core`: immutable types, validated simulation config, event dispatch and engine.
- `market`: OHLCV CSV parsing, synthetic bars, chronological replay and price/time book.
- `quant`: indicators, statistics, correlations and mathematical model helpers.
- `strategies`: strategy protocol and independent examples.
- `execution`: configurable simulated costs and conservative next-candle fills.
- `risk`: strategy-independent position, exposure and drawdown gates.
- `backtesting`: chronological replay and out-of-sample window utilities.
- `ai`: past-only features, chronological splitting, optional ML estimators, evaluation records.
- `api`, `frontend`: JSON research surface and responsive dashboard.

## Extension points

Implement the `Strategy` protocol (`name` and `on_bar`) for strategy plugins. Data adapters should
emit sorted timezone-aware `Bar` values. Execution models are approximations and must make cost and
fill assumptions explicit. A close-time decision must not fill at that same close; the included
backtester submits at close and attempts execution on the next bar open.
