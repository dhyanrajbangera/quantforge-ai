"""Small synchronous event bus with deterministic handler ordering."""

from collections import defaultdict
from collections.abc import Callable
import logging

from quantforge.core.data_models import MarketEvent

logger = logging.getLogger(__name__)
EventHandler = Callable[[MarketEvent], None]


class EventBus:
    """Dispatch events to registered handlers in registration order."""

    def __init__(self) -> None:
        self._handlers: dict[str, list[EventHandler]] = defaultdict(list)

    def subscribe(self, event_type: str, handler: EventHandler) -> None:
        if not event_type.strip():
            raise ValueError("event_type cannot be empty")
        if handler not in self._handlers[event_type]:
            self._handlers[event_type].append(handler)

    def unsubscribe(self, event_type: str, handler: EventHandler) -> None:
        handlers = self._handlers.get(event_type, [])
        if handler in handlers:
            handlers.remove(handler)

    def publish(self, event: MarketEvent) -> None:
        for handler in tuple(self._handlers.get(event.event_type, ())):
            try:
                handler(event)
            except Exception:
                logger.exception("Event handler failed for %s", event.event_type)
                raise
