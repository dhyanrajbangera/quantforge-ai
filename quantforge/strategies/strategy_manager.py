"""Registry for independently configurable strategy plugins."""
from quantforge.strategies.base_strategy import Strategy


class StrategyManager:
    def __init__(self) -> None: self._strategies: dict[str,Strategy]={}
    def register(self, strategy: Strategy) -> None:
        if not strategy.name or strategy.name in self._strategies: raise ValueError("strategy name must be non-empty and unique")
        self._strategies[strategy.name]=strategy
    def get(self, name: str) -> Strategy: return self._strategies[name]
    def names(self) -> list[str]: return sorted(self._strategies)
