"""Price-time priority limit order book and simulated market matching."""

from dataclasses import dataclass
from itertools import count

from quantforge.core.data_models import Order, Side


@dataclass(frozen=True, slots=True)
class Fill:
    order_id: str
    symbol: str
    side: Side
    price: float
    quantity: float


class OrderBook:
    """Single-symbol book. Better prices match first, then earlier submissions."""
    def __init__(self, symbol: str) -> None:
        self.symbol = symbol
        self._sequence = count()
        self._bids: list[tuple[float, int, Order, float]] = []
        self._asks: list[tuple[float, int, Order, float]] = []

    @property
    def best_bid(self) -> float | None:
        return max((p for p, _, _, q in self._bids if q > 0), default=None)

    @property
    def best_ask(self) -> float | None:
        return min((p for p, _, _, q in self._asks if q > 0), default=None)

    @property
    def spread(self) -> float | None:
        return None if self.best_bid is None or self.best_ask is None else self.best_ask - self.best_bid

    def depth(self, levels: int = 10) -> dict[str, list[tuple[float, float]]]:
        if levels <= 0:
            raise ValueError("levels must be positive")
        bids: dict[float, float] = {}
        asks: dict[float, float] = {}
        for price, _, _, qty in self._bids:
            if qty > 0: bids[price] = bids.get(price, 0) + qty
        for price, _, _, qty in self._asks:
            if qty > 0: asks[price] = asks.get(price, 0) + qty
        return {"bids": sorted(bids.items(), reverse=True)[:levels],
                "asks": sorted(asks.items())[:levels]}

    def submit(self, order: Order) -> list[Fill]:
        if order.symbol != self.symbol:
            raise ValueError("order symbol does not match book")
        qty = order.quantity
        fills = []
        opposite = self._asks if order.side is Side.BUY else self._bids
        # Price/time order; consume the best resting orders that cross the limit (or market).
        opposite.sort(key=lambda item: (item[0] if order.side is Side.BUY else -item[0], item[1]))
        for i, (price, seq, resting, available) in enumerate(opposite):
            crosses = order.limit_price is None or (price <= order.limit_price if order.side is Side.BUY else price >= order.limit_price)
            if not crosses: break
            traded = min(qty, available)
            fills.append(Fill(order.order_id, self.symbol, order.side, price, traded))
            qty -= traded
            opposite[i] = (price, seq, resting, available - traded)
            if qty <= 1e-12: break
        opposite[:] = [item for item in opposite if item[3] > 1e-12]
        if qty > 1e-12 and order.limit_price is not None:
            own = self._bids if order.side is Side.BUY else self._asks
            own.append((order.limit_price, next(self._sequence), order, qty))
        return fills
