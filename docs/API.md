# API reference

Read routes expose generated research data. POST routes accept simulation-only orders, datasets or
run settings; none contacts an outside venue or real account.

| Route | Result |
|---|---|
| `/api/health` | Service and simulation-only status |
| `/api/market?count=300` | OHLCV bars (count 20–5000) and source label |
| `/api/orderbook` | Seeded simulated bid/ask depth and spread |
| `POST /api/orderbook/orders` | Match a market/limit order against the in-memory demo book |
| `POST /api/orderbook/reset` | Restore initial simulated depth |
| `/api/strategies` | Momentum and mean-reversion synthetic backtest summaries |
| `/api/backtest?strategy=momentum&count=300` | Equity curve, fills, fees and performance metrics |
| `POST /api/backtest/run` | Run a configured strategy on synthetic or submitted OHLCV bars |
| `/api/analytics` | Synthetic return/volatility, anomaly count, latest trailing features |
| `/api/ai` | Chronological split and model research metadata, no predictive claim |
| `POST /api/ai/compare` | Train and compare tree models on a chronological split; saves run metadata locally |
| `/api/risk` | Risk limits and independent gate outcomes |
| `/api/experiments` | Reproducible example run metadata |
| `/api/system` | Runtime, feed and execution-mode status |

Interactive OpenAPI docs are available at `/docs` while the service is running.

CSV uploads use JSON bar records with ISO-8601 timestamps and OHLCV fields. A single symbol and at
most 5,000 rows are accepted. Order-book changes remain in process memory; model comparison records
are written to ignored `datasets/experiments/` on this machine.

`POST /api/ai/compare` returns `503` with an install hint when the optional `ml` extra is missing.
