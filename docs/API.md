# API reference

All endpoints are read-only GET routes and return generated research data. They do not submit
orders or read a live market feed.

| Route | Result |
|---|---|
| `/api/health` | Service and simulation-only status |
| `/api/market?count=300` | OHLCV bars (count 20–5000) and source label |
| `/api/orderbook` | Seeded simulated bid/ask depth and spread |
| `/api/strategies` | Momentum and mean-reversion synthetic backtest summaries |
| `/api/backtest?strategy=momentum&count=300` | Equity curve, fills, fees and performance metrics |
| `/api/analytics` | Synthetic return/volatility, anomaly count, latest trailing features |
| `/api/ai` | Chronological split and model research metadata, no predictive claim |
| `/api/risk` | Risk limits and independent gate outcomes |
| `/api/experiments` | Reproducible example run metadata |
| `/api/system` | Runtime, feed and execution-mode status |

Interactive OpenAPI docs are available at `/docs` while the service is running.
