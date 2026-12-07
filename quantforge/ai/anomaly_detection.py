"""Robust z-score anomaly flags for exploratory diagnostics."""
from statistics import median


def robust_zscores(values: list[float]) -> list[float]:
    if not values: return []
    center=median(values); deviations=[abs(x-center) for x in values]; mad=median(deviations)
    return [0.0 if mad==0 else 0.67448975*(x-center)/mad for x in values]


def detect(values: list[float], threshold: float=3.5) -> list[bool]:
    if threshold<=0: raise ValueError("threshold must be positive")
    return [abs(z)>=threshold for z in robust_zscores(values)]
