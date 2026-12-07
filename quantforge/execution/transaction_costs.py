"""Configurable simulated transaction charges."""


def estimate(quantity: float, price: float, fee_bps: float = 1.0, minimum_fee: float = 0.0) -> float:
    if quantity < 0 or price <= 0 or fee_bps < 0 or minimum_fee < 0: raise ValueError("invalid fee inputs")
    return max(minimum_fee, quantity*price*fee_bps/10_000) if quantity else 0.0
