"""Moving-average trend-following signal example."""
from collections import defaultdict, deque
from quantforge.core.data_models import Bar
from quantforge.strategies.base_strategy import Signal, StrategyBase


class MomentumStrategy(StrategyBase):
    name = "momentum"
    def __init__(self, fast: int = 10, slow: int = 30) -> None:
        super().__init__()
        if fast <= 0 or slow <= fast: raise ValueError("require 0 < fast < slow")
        self.fast=fast; self.slow=slow; self._prices: dict[str, deque[float]]=defaultdict(lambda: deque(maxlen=slow))
    def on_bar(self, bar: Bar) -> Signal | None:
        p=self._prices[bar.symbol]; p.append(bar.close)
        if len(p) < self.slow: return None
        target=1.0 if sum(list(p)[-self.fast:])/self.fast > sum(p)/self.slow else -1.0
        self.record_position(bar.symbol,target)
        return Signal(bar.symbol,target,"fast/slow moving-average crossover")
