"""Typed event payloads for market state changes."""

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True, slots=True)
class Halt:
    symbol: str
    timestamp: datetime
    reason: str


@dataclass(frozen=True, slots=True)
class VolatilityShock:
    symbol: str
    timestamp: datetime
    multiplier: float

    def __post_init__(self) -> None:
        if self.multiplier <= 0:
            raise ValueError("multiplier must be positive")
