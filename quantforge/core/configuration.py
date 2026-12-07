"""Validated configuration for a reproducible, simulation-only engine."""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True, slots=True)
class EngineConfig:
    """Runtime settings. Live brokerage execution is intentionally unsupported."""

    seed: int = 7
    starting_cash: float = 100_000.0
    base_currency: str = "USD"
    mode: str = "research"
    max_events: int = 100_000

    def __post_init__(self) -> None:
        if not isfinite(self.starting_cash) or self.starting_cash <= 0:
            raise ValueError("starting_cash must be positive")
        if not self.base_currency.strip():
            raise ValueError("base_currency cannot be empty")
        if self.mode not in {"research", "paper"}:
            raise ValueError("mode must be 'research' or 'paper'; live execution is unsupported")
        if self.max_events <= 0:
            raise ValueError("max_events must be positive")
