"""Simple, explicitly parameterized mathematical models."""
from math import exp, sqrt
import random


def geometric_brownian_path(start: float, drift: float, volatility: float, steps: int,
                            dt: float = 1/252, seed: int = 7) -> list[float]:
    if start <= 0 or volatility < 0 or steps < 0 or dt <= 0:
        raise ValueError("start and dt must be positive; volatility and steps non-negative")
    rng=random.Random(seed); path=[start]; price=start
    for _ in range(steps):
        price *= exp((drift-0.5*volatility**2)*dt + volatility*sqrt(dt)*rng.gauss(0,1))
        path.append(price)
    return path
