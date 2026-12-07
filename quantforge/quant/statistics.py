"""Dependency-light return, risk, and distribution statistics."""

from math import sqrt
from statistics import mean, pstdev
from collections.abc import Sequence


def returns(prices: Sequence[float], *, logarithmic: bool = False) -> list[float]:
    if any(p <= 0 for p in prices): raise ValueError("prices must be positive")
    if logarithmic:
        from math import log
        return [log(b / a) for a, b in zip(prices, prices[1:])]
    return [(b / a) - 1 for a, b in zip(prices, prices[1:])]


def moving_average(values: Sequence[float], window: int) -> list[float | None]:
    _window(window, len(values)); out: list[float | None] = [None] * len(values)
    for i in range(window - 1, len(values)):
        out[i] = mean(values[i-window+1:i+1])
    return out


def ema(values: Sequence[float], span: int) -> list[float | None]:
    _window(span, len(values)); out: list[float | None] = [None] * (span - 1)
    current = mean(values[:span]); out.append(current); alpha = 2 / (span + 1)
    for value in values[span:]:
        current = alpha * value + (1 - alpha) * current; out.append(current)
    return out


def rsi(prices: Sequence[float], period: int = 14) -> list[float | None]:
    _window(period, len(prices) - 1)
    changes = [b-a for a, b in zip(prices, prices[1:])]
    gains = [max(0, c) for c in changes]; losses = [max(0, -c) for c in changes]
    out: list[float | None] = [None] * period
    avg_gain = mean(gains[:period]); avg_loss = mean(losses[:period])
    def value(g: float, l: float) -> float: return 100.0 if l == 0 else 100 - 100 / (1 + g/l)
    out.append(value(avg_gain, avg_loss))
    for gain, loss in zip(gains[period:], losses[period:]):
        avg_gain = ((period-1)*avg_gain + gain)/period
        avg_loss = ((period-1)*avg_loss + loss)/period
        out.append(value(avg_gain, avg_loss))
    return out


def macd(prices: Sequence[float], fast: int = 12, slow: int = 26, signal: int = 9) -> dict[str, list[float | None]]:
    if fast >= slow: raise ValueError("fast period must be less than slow period")
    f, s = ema(prices, fast), ema(prices, slow)
    line = [None if a is None or b is None else a-b for a,b in zip(f,s)]
    valid = [x for x in line if x is not None]
    sig_valid = ema(valid, signal) if len(valid) >= signal else [None]*len(valid)
    signal_line: list[float | None] = [None]*(len(line)-len(sig_valid))+sig_valid
    hist = [None if a is None or b is None else a-b for a,b in zip(line,signal_line)]
    return {"macd": line, "signal": signal_line, "histogram": hist}


def bollinger(prices: Sequence[float], window: int = 20, deviations: float = 2.0) -> dict[str, list[float | None]]:
    _window(window, len(prices)); mid = moving_average(prices, window)
    upper: list[float | None] = []; lower: list[float | None] = []
    for i, center in enumerate(mid):
        if center is None: upper.append(None); lower.append(None); continue
        sd = pstdev(prices[i-window+1:i+1]); upper.append(center + deviations*sd); lower.append(center - deviations*sd)
    return {"middle": mid, "upper": upper, "lower": lower}


def volatility(values: Sequence[float], *, periods_per_year: int = 252) -> float:
    if len(values) < 2 or periods_per_year <= 0: raise ValueError("at least two returns and positive annualization required")
    return pstdev(values) * sqrt(periods_per_year)


def sharpe(values: Sequence[float], risk_free_rate: float = 0.0, periods_per_year: int = 252) -> float:
    if len(values) < 2: raise ValueError("at least two returns required")
    excess = [v-risk_free_rate/periods_per_year for v in values]; sd = pstdev(excess)
    return 0.0 if sd == 0 else mean(excess)/sd*sqrt(periods_per_year)


def sortino(values: Sequence[float], target: float = 0.0, periods_per_year: int = 252) -> float:
    downside = [min(0.0, v-target/periods_per_year) for v in values]
    dd = sqrt(mean([x*x for x in downside])) if downside else 0
    return 0.0 if dd == 0 else mean(values)/dd*sqrt(periods_per_year)


def max_drawdown(equity: Sequence[float]) -> float:
    if not equity or any(x <= 0 for x in equity): raise ValueError("equity must be positive and non-empty")
    peak = equity[0]; worst = 0.0
    for value in equity:
        peak = max(peak, value); worst = max(worst, (peak-value)/peak)
    return worst


def value_at_risk(values: Sequence[float], confidence: float = 0.95) -> float:
    if not values or not 0 < confidence < 1: raise ValueError("values required and confidence must be between 0 and 1")
    ordered = sorted(values); index = max(0, min(len(ordered)-1, int((1-confidence)*len(ordered))))
    return -ordered[index]


def describe_returns(values: Sequence[float]) -> dict[str, float | int]:
    """Sample distribution summary with population skew and excess kurtosis."""
    if not values: raise ValueError("returns cannot be empty")
    center=mean(values); sd=pstdev(values)
    if sd == 0: skewness=0.0; excess_kurtosis=0.0
    else:
        standardized=[(x-center)/sd for x in values]
        skewness=mean([x**3 for x in standardized])
        excess_kurtosis=mean([x**4 for x in standardized])-3
    ordered=sorted(values)
    def percentile(q: float) -> float:
        return ordered[min(len(ordered)-1,max(0,int((len(ordered)-1)*q)))]
    return {"count":len(values),"mean":center,"std":sd,"min":ordered[0],"max":ordered[-1],
            "p05":percentile(.05),"median":percentile(.5),"p95":percentile(.95),
            "skewness":skewness,"excess_kurtosis":excess_kurtosis}


def correlation(x: Sequence[float], y: Sequence[float]) -> float:
    if len(x) != len(y) or len(x) < 2: raise ValueError("equal series of length at least 2 required")
    mx,my = mean(x),mean(y); dx=[a-mx for a in x]; dy=[b-my for b in y]
    den=sqrt(sum(a*a for a in dx)*sum(b*b for b in dy))
    return 0.0 if den == 0 else sum(a*b for a,b in zip(dx,dy))/den


def _window(window: int, length: int) -> None:
    if window <= 0 or length < window: raise ValueError("window must be positive and no larger than input")
