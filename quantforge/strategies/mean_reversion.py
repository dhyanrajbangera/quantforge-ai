"""Rolling z-score mean-reversion signal example."""
from collections import defaultdict, deque
from statistics import mean, pstdev
from quantforge.core.data_models import Bar
from quantforge.strategies.base_strategy import Signal, StrategyBase


class MeanReversionStrategy(StrategyBase):
    name = "mean_reversion"
    def __init__(self, window: int = 30, entry_z: float = 2.0) -> None:
        super().__init__()
        if window < 3 or entry_z <= 0: raise ValueError("window must be >= 3 and entry_z positive")
        self.window=window; self.entry_z=entry_z
        self._prices: dict[str,deque[float]]=defaultdict(lambda: deque(maxlen=window))
    def on_bar(self, bar: Bar) -> Signal | None:
        values=self._prices[bar.symbol]; values.append(bar.close)
        if len(values) < self.window: return None
        sd=pstdev(values); z=0 if sd == 0 else (bar.close-mean(values))/sd
        target=-1.0 if z >= self.entry_z else 1.0 if z <= -self.entry_z else 0.0
        self.record_position(bar.symbol,target)
        return Signal(bar.symbol,target,f"rolling z-score {z:.3f}")
