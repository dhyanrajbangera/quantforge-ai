"""Simple explicit slippage models."""
from quantforge.core.data_models import Side


def fixed_bps(price: float, side: Side, basis_points: float = 2.0) -> float:
    if price <= 0 or basis_points < 0: raise ValueError("positive price and non-negative slippage required")
    factor=1+basis_points/10_000 if side is Side.BUY else 1-basis_points/10_000
    return price*factor


def volume_impact(price: float, side: Side, quantity: float, visible_liquidity: float, coefficient: float = 0.1) -> float:
    if price <= 0 or quantity < 0 or visible_liquidity <= 0 or coefficient < 0: raise ValueError("invalid impact inputs")
    impact=coefficient*(quantity/visible_liquidity)**0.5/100
    return price*(1+impact if side is Side.BUY else 1-impact)
