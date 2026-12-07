# Strategy development

Strategies implement `name` and `on_bar(bar) -> Signal | None`. Signals express a target unit
position in the examples; they do not send executable broker orders. Keep state local to a strategy
instance, reject invalid parameters, and use only data already observed.

```python
from quantforge.core.data_models import Bar
from quantforge.strategies.base_strategy import Signal, StrategyBase

class HoldOnce(StrategyBase):
    name = "hold_once"
    def on_bar(self, bar: Bar) -> Signal:
        return Signal(bar.symbol, 1.0, "example target")
```

Use `run_backtest` on chronological bars. Test warm-up behavior, signal timing, symbols, and sizing.
Fills occur at the next candle open subject to volume caps and costs; this does not model queue
position or real exchange matching.
