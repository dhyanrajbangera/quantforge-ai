"""Strategy protocol and common signal type."""
from dataclasses import dataclass
from typing import Protocol
from quantforge.core.data_models import Bar


@dataclass(frozen=True, slots=True)
class Signal:
    symbol: str
    target: float  # target units; bounded to [-1, 1] by example strategies
    reason: str


class Strategy(Protocol):
    name: str
    def on_bar(self, bar: Bar) -> Signal | None: ...


class StrategyBase:
    name = "base"
    def __init__(self) -> None: self.positions: dict[str, float] = {}
    def on_bar(self, bar: Bar) -> Signal | None: raise NotImplementedError
    def position(self, symbol: str) -> float: return self.positions.get(symbol, 0.0)
    def record_position(self, symbol: str, target: float) -> None: self.positions[symbol] = target
