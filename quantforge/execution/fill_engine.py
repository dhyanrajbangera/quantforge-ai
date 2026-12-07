"""Candle-based fill approximation that avoids same-bar lookahead."""
from dataclasses import dataclass
from quantforge.core.data_models import Bar, Order, Side


@dataclass(frozen=True, slots=True)
class SimulatedFill:
    order_id: str
    symbol: str
    side: Side
    quantity: float
    price: float
    fee: float


def fill_on_next_bar(order: Order, bar: Bar, *, spread_bps: float = 2.0,
                     slippage_bps: float = 2.0, fee_bps: float = 1.0,
                     max_volume_fraction: float = 0.1) -> SimulatedFill | None:
    """Fill at the next bar open plus costs, capped by its volume; limit crossing is conservative."""
    if order.symbol != bar.symbol: raise ValueError("symbol mismatch")
    if bar.timestamp <= order.timestamp: raise ValueError("fill bar must follow order timestamp")
    if not 0 < max_volume_fraction <= 1 or min(spread_bps,slippage_bps,fee_bps)<0:
        raise ValueError("invalid execution cost or volume fraction")
    qty=min(order.quantity,bar.volume*max_volume_fraction)
    if qty <= 0: return None
    cost=(spread_bps/2+slippage_bps)/10_000
    price=bar.open*(1+cost if order.side is Side.BUY else 1-cost)
    if order.limit_price is not None and (price>order.limit_price if order.side is Side.BUY else price<order.limit_price): return None
    from quantforge.execution.transaction_costs import estimate
    return SimulatedFill(order.order_id,order.symbol,order.side,qty,price,estimate(qty,price,fee_bps))
