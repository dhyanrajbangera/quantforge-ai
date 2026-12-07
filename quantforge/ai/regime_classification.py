"""Transparent rolling volatility/trend regime labels for exploratory diagnostics."""
from collections.abc import Sequence
from quantforge.quant.statistics import returns


def classify_regimes(prices: Sequence[float], window: int = 20) -> list[str | None]:
    """Label each point using only its trailing window; thresholds are sample-relative.

    The descriptive labels are not fitted forecasts: low/high volatility is relative to the
    current sample's rolling volatility median and trend is the sign of trailing return.
    """
    if window < 2: raise ValueError("window must be at least 2")
    if any(p <= 0 for p in prices): raise ValueError("prices must be positive")
    rolling=[]
    for i in range(len(prices)):
        left=max(0,i-window+1); chunk=list(prices[left:i+1])
        rolling.append((chunk[-1]/chunk[0]-1, returns(chunk)))
    vols=[]
    from statistics import pstdev
    for _, ret in rolling: vols.append(pstdev(ret) if len(ret)>1 else 0.0)
    threshold=sorted(vols)[len(vols)//2] if vols else 0.0
    return [None if i < window-1 else f"{'high' if vols[i] > threshold else 'low'}_vol_{'up' if rolling[i][0]>=0 else 'down'}"
            for i in range(len(prices))]
