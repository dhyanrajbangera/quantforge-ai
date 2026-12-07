"""Volatility estimators."""
from collections.abc import Sequence
from statistics import pstdev
from math import sqrt

from quantforge.quant.statistics import volatility


def parkinson(highs: Sequence[float], lows: Sequence[float], periods_per_year: int = 252) -> float:
    if len(highs) != len(lows) or not highs or periods_per_year <= 0:
        raise ValueError("equal non-empty high/low arrays and positive annualization required")
    if any(h <= l or l <= 0 for h,l in zip(highs,lows)): raise ValueError("high must exceed positive low")
    from math import log
    return sqrt(periods_per_year * sum(log(h/l)**2 for h,l in zip(highs,lows)) / (4*len(highs)*log(2)))


__all__ = ["parkinson", "volatility"]
