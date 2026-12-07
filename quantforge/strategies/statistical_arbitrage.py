"""Two-asset spread strategy for controlled synthetic research."""
from collections import deque
from statistics import mean, pstdev


class PairSpread:
    def __init__(self, window: int = 40, entry_z: float = 2.0) -> None:
        if window < 3 or entry_z <= 0: raise ValueError("window >= 3 and positive entry_z required")
        self.window=window; self.entry_z=entry_z; self._spread: deque[float]=deque(maxlen=window)
    def on_prices(self, first: float, second: float, beta: float = 1.0) -> dict[str, float] | None:
        if min(first,second) <= 0: raise ValueError("prices must be positive")
        self._spread.append(first-beta*second)
        if len(self._spread)<self.window: return None
        values=list(self._spread); sd=pstdev(values); z=0 if sd==0 else (values[-1]-mean(values))/sd
        direction=-1.0 if z>=self.entry_z else 1.0 if z<=-self.entry_z else 0.0
        return {"first":direction,"second":-direction*beta,"zscore":z}
