from datetime import datetime, timezone
import unittest

from quantforge.core import Bar, EngineConfig, EventEngine, MarketEvent, Quote, Tick

NOW = datetime(2025, 1, 2, tzinfo=timezone.utc)


class CoreTests(unittest.TestCase):
    def test_bar_validation(self):
        self.assertEqual(Bar("XYZ", NOW, 10, 12, 9, 11, 100).high, 12)
        with self.assertRaises(ValueError): Bar("XYZ", NOW, 10, 10.5, 9, 11, 100)
        with self.assertRaises(ValueError): Bar("XYZ", datetime(2025, 1, 2), 10, 12, 9, 11, 100)

    def test_tick_and_quote_metrics(self):
        self.assertEqual(Tick("XYZ", NOW, 10, 2).size, 2)
        self.assertAlmostEqual(Quote("XYZ", NOW, 10, 10.25, 4, 3).spread, .25)

    def test_event_engine_fifo(self):
        engine = EventEngine(); received = []
        engine.event_bus.subscribe("test", lambda event: received.append(event.payload))
        engine.submit(MarketEvent("test", NOW, "first")); engine.submit(MarketEvent("test", NOW, "second"))
        self.assertEqual(engine.run(), 2); self.assertEqual(received, ["first", "second"])

    def test_event_limit_keeps_remaining_queue(self):
        engine = EventEngine(EngineConfig(max_events=1))
        engine.submit(MarketEvent("test", NOW, 1)); engine.submit(MarketEvent("test", NOW, 2))
        with self.assertRaises(RuntimeError): engine.run()
        self.assertEqual(len(engine._queue), 1)
