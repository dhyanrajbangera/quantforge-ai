"""Replay market bars as a deterministic event stream."""

from collections.abc import Iterable, Iterator

from quantforge.core.data_models import Bar, MarketEvent


def replay(bars: Iterable[Bar]) -> Iterator[MarketEvent]:
    previous = None
    for bar in bars:
        if previous is not None and bar.timestamp <= previous:
            raise ValueError("market replay requires strictly chronological bars")
        previous = bar.timestamp
        yield MarketEvent("bar", bar.timestamp, bar)
