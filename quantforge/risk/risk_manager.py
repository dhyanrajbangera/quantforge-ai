"""Strategy-independent pre-trade and portfolio-level risk gates."""
from dataclasses import dataclass
from math import isfinite
from quantforge.risk.portfolio_exposure import gross_exposure
from quantforge.quant.statistics import max_drawdown
from quantforge.quant.statistics import volatility


@dataclass(frozen=True, slots=True)
class RiskLimits:
    max_position_units: float = 1000.0
    max_gross_exposure: float = 250_000.0
    max_drawdown: float = 0.25
    max_annualized_volatility: float = 2.0

    def __post_init__(self) -> None:
        if (not all(isfinite(x) for x in (self.max_position_units,self.max_gross_exposure,self.max_drawdown,self.max_annualized_volatility))
            or min(self.max_position_units,self.max_gross_exposure,self.max_annualized_volatility)<=0
            or not 0<self.max_drawdown<1):
            raise ValueError("risk limits must be positive and drawdown between 0 and 1")


class RiskManager:
    def __init__(self, limits: RiskLimits | None = None) -> None: self.limits=limits or RiskLimits()
    def validate_target(self, symbol: str, quantity: float, positions: dict[str,float],
                        prices: dict[str,float]) -> tuple[bool,str]:
        if abs(quantity)>self.limits.max_position_units: return False,"position limit exceeded"
        projected=dict(positions); projected[symbol]=quantity
        if symbol not in prices or prices[symbol]<=0: return False,"a valid current price is required"
        if gross_exposure(projected,prices)>self.limits.max_gross_exposure: return False,"gross exposure limit exceeded"
        return True,"accepted"
    def validate_equity(self, equity: list[float]) -> tuple[bool,str]:
        if len(equity)<2: return True,"accepted"
        return (False,"maximum drawdown limit exceeded") if max_drawdown(equity)>self.limits.max_drawdown else (True,"accepted")
    def validate_returns(self, periodic_returns: list[float], periods_per_year: int=252) -> tuple[bool,str]:
        if len(periodic_returns)<2: return True,"accepted"
        observed=volatility(periodic_returns,periods_per_year=periods_per_year)
        return (False,"annualized volatility limit exceeded") if observed>self.limits.max_annualized_volatility else (True,"accepted")
