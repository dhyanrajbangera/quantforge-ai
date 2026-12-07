from datetime import datetime, timezone

import pytest

from quantforge.core import Bar, EngineConfig, EventEngine, MarketEvent, Quote, Tick

NOW = datetime(2025, 1, 2, tzinfo=timezone.utc)


def test_bar_validates_ohlc_and_timestamp() -> None:
    assert Bar("XYZ", NOW, 10, 12, 9, 11, 100).high == 12
    with pytest.raises(ValueError, match="contain"):
        Bar("XYZ", NOW, 10, 10.5, 9, 11, 100)
    with pytest.raises(ValueError, match="timezone-aware"):
        Bar("XYZ", datetime(2025, 1, 2), 10, 12, 9, 11, 100)


def test_tick_and_quote_metrics() -> None:
    assert Tick("XYZ", NOW, 10, 2).size == 2
    assert Quote("XYZ", NOW, 10, 10.25, 4, 3).spread == pytest.approx(0.25)


def test_event_engine_dispatches_fifo() -> None:
    engine = EventEngine()
    received: list[str] = []
    engine.event_bus.subscribe("test", lambda event: received.append(str(event.payload)))
    engine.submit(MarketEvent("test", NOW, "first"))
    engine.submit(MarketEvent("test", NOW, "second"))
    assert engine.run() == 2
    assert received == ["first", "second"]


def test_engine_enforces_event_limit_without_dropping_queue() -> None:
    engine = EventEngine(EngineConfig(max_events=1))
    engine.submit(MarketEvent("test", NOW, 1))
    engine.submit(MarketEvent("test", NOW, 2))
    with pytest.raises(RuntimeError, match="event limit"):
        engine.run()
    assert len(engine._queue) == 1
