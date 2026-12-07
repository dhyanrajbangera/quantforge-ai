"""Candle replay backtester with next-bar execution, fees, cash, and risk gates."""
from quantforge.core.data_models import Bar, Order, Side
from quantforge.execution.fill_engine import fill_on_next_bar
from quantforge.risk.risk_manager import RiskManager
from quantforge.strategies.base_strategy import Strategy
from quantforge.backtesting.performance import summarize


def run_backtest(bars: list[Bar], strategy: Strategy, *, starting_cash: float = 100_000.0,
                 risk: RiskManager | None = None) -> dict:
    if starting_cash<=0: raise ValueError("starting_cash must be positive")
    if any(b.timestamp<=a.timestamp for a,b in zip(bars,bars[1:])): raise ValueError("bars must be chronological")
    if not bars: return {"equity":[],"trades":[],"metrics":{}}
    risk=risk or RiskManager(); cash=starting_cash; positions={}; marks={}; equity=[]; trades=[]
    for i,bar in enumerate(bars):
        marks[bar.symbol]=bar.close
        signal=strategy.on_bar(bar)
        if signal is not None and i+1<len(bars):
            current=positions.get(bar.symbol,0.0); desired=signal.target
            allowed,_=risk.validate_target(bar.symbol,desired,positions,marks)
            if allowed:
                delta=desired-current
                if abs(delta)>1e-12:
                    order=Order(f"{len(trades)+1}",bar.symbol,Side.BUY if delta>0 else Side.SELL,abs(delta),bar.timestamp)
                    fill=fill_on_next_bar(order,bars[i+1])
                    if fill:
                        signed=fill.quantity if delta>0 else -fill.quantity
                        cash-=signed*fill.price+fill.fee; positions[bar.symbol]=current+signed
                        trades.append({"order_id":fill.order_id,"symbol":fill.symbol,"side":fill.side.value,
                                       "quantity":fill.quantity,"price":fill.price,"fee":fill.fee,
                                       "timestamp":bars[i+1].timestamp.isoformat()})
        portfolio=cash+sum(q*marks.get(s,0) for s,q in positions.items())
        equity.append(portfolio)
    return {"equity":equity,"trades":trades,"metrics":summarize(equity)}
