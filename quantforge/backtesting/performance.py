"""Backtest metrics based on realized equity and periodic returns."""
from quantforge.quant.statistics import max_drawdown, sharpe, sortino, value_at_risk


def summarize(equity: list[float]) -> dict[str,float]:
    if not equity or any(x<=0 for x in equity): raise ValueError("positive non-empty equity series required")
    rets=[b/a-1 for a,b in zip(equity,equity[1:])]
    return {"initial_equity":equity[0],"final_equity":equity[-1],
            "total_return":equity[-1]/equity[0]-1,"max_drawdown":max_drawdown(equity),
            "sharpe":sharpe(rets) if len(rets)>=2 else 0.0,
            "sortino":sortino(rets) if rets else 0.0,
            "var_95":value_at_risk(rets) if rets else 0.0}
