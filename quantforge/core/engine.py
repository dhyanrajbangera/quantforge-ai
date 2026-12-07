"""Deterministic event engine foundation for research and simulation."""

from collections import deque
import logging

from quantforge.core.configuration import EngineConfig
from quantforge.core.data_models import MarketEvent
from quantforge.core.event_system import EventBus

logger = logging.getLogger(__name__)


class EventEngine:
    """FIFO event loop with an explicit per-run safety bound."""

    def __init__(self, config: EngineConfig | None = None, event_bus: EventBus | None = None) -> None:
        self.config = config or EngineConfig()
        self.event_bus = event_bus or EventBus()
        self._queue: deque[MarketEvent] = deque()
        self.processed_events = 0

    def submit(self, event: MarketEvent) -> None:
        """Queue an event for processing."""
        self._queue.append(event)

    def run(self) -> int:
        """Process queued events in FIFO order and return the count processed."""
        processed_this_run = 0
        while self._queue:
            if processed_this_run >= self.config.max_events:
                raise RuntimeError("event limit exceeded; remaining events stay queued")
            event = self._queue.popleft()
            self.event_bus.publish(event)
            processed_this_run += 1
            self.processed_events += 1
        logger.info("Processed %d events", processed_this_run)
        return processed_this_run
