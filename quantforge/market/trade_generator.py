"""Deterministic synthetic OHLCV generation for examples and development."""

from datetime import datetime, timedelta, timezone
import math
import random

from quantforge.core.data_models import Bar


def synthetic_bars(
    symbol: str = "QF-DEMO", *, count: int = 500, seed: int = 7,
    start_price: float = 100.0, interval_seconds: int = 60,
) -> list[Bar]:
    """Generate reproducible geometric-return candles; outputs are synthetic, never live data."""
    if count <= 0 or start_price <= 0 or interval_seconds <= 0:
        raise ValueError("count, start_price, and interval_seconds must be positive")
    rng = random.Random(seed)
    now = datetime(2025, 1, 1, tzinfo=timezone.utc)
    price = start_price
    result = []
    for i in range(count):
        opened = price
        shock = rng.gauss(0.00015 + 0.0002 * math.sin(i / 35), 0.008)
        closed = max(0.01, opened * math.exp(shock))
        high = max(opened, closed) * (1 + abs(rng.gauss(0, 0.002)))
        low = min(opened, closed) * (1 - min(0.02, abs(rng.gauss(0, 0.002))))
        result.append(Bar(symbol, now + timedelta(seconds=interval_seconds * i), opened,
                           high, low, closed, rng.uniform(100, 1000)))
        price = closed
    return result
