"""Validated, immutable market and order data types used across the framework."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from math import isfinite


def _check_timestamp(value: datetime) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("timestamps must be timezone-aware")


def _positive(name: str, value: float, *, allow_zero: bool = False) -> None:
    invalid = not isfinite(value) or (value < 0 if allow_zero else value <= 0)
    if invalid:
        qualifier = "non-negative" if allow_zero else "positive"
        raise ValueError(f"{name} must be {qualifier}")


class Side(StrEnum):
    BUY = "buy"
    SELL = "sell"


@dataclass(frozen=True, slots=True)
class Tick:
    symbol: str
    timestamp: datetime
    price: float
    size: float

    def __post_init__(self) -> None:
        _check_timestamp(self.timestamp)
        if not self.symbol.strip():
            raise ValueError("symbol cannot be empty")
        _positive("price", self.price)
        _positive("size", self.size)


@dataclass(frozen=True, slots=True)
class Bar:
    symbol: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float

    def __post_init__(self) -> None:
        _check_timestamp(self.timestamp)
        if not self.symbol.strip():
            raise ValueError("symbol cannot be empty")
        for name in ("open", "high", "low", "close"):
            _positive(name, getattr(self, name))
        _positive("volume", self.volume, allow_zero=True)
        if self.low > min(self.open, self.close) or self.high < max(self.open, self.close):
            raise ValueError("bar high/low must contain open and close")
        if self.low > self.high:
            raise ValueError("bar low cannot exceed high")


@dataclass(frozen=True, slots=True)
class Quote:
    symbol: str
    timestamp: datetime
    bid: float
    ask: float
    bid_size: float = 0.0
    ask_size: float = 0.0

    def __post_init__(self) -> None:
        _check_timestamp(self.timestamp)
        if not self.symbol.strip():
            raise ValueError("symbol cannot be empty")
        _positive("bid", self.bid)
        _positive("ask", self.ask)
        _positive("bid_size", self.bid_size, allow_zero=True)
        _positive("ask_size", self.ask_size, allow_zero=True)
        if self.bid > self.ask:
            raise ValueError("bid cannot exceed ask")

    @property
    def spread(self) -> float:
        """Absolute quoted spread."""
        return self.ask - self.bid


@dataclass(frozen=True, slots=True)
class Order:
    order_id: str
    symbol: str
    side: Side
    quantity: float
    timestamp: datetime
    limit_price: float | None = None

    def __post_init__(self) -> None:
        _check_timestamp(self.timestamp)
        if not self.order_id.strip() or not self.symbol.strip():
            raise ValueError("order_id and symbol cannot be empty")
        if not isinstance(self.side, Side):
            raise ValueError("side must be a Side value")
        _positive("quantity", self.quantity)
        if self.limit_price is not None:
            _positive("limit_price", self.limit_price)


@dataclass(frozen=True, slots=True)
class MarketEvent:
    """An immutable event envelope for data passed through the event engine."""

    event_type: str
    timestamp: datetime
    payload: object

    def __post_init__(self) -> None:
        _check_timestamp(self.timestamp)
        if not self.event_type.strip():
            raise ValueError("event_type cannot be empty")
