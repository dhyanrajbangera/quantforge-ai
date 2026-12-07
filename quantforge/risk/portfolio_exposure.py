"""Portfolio exposure summaries."""


def gross_exposure(positions: dict[str,float], prices: dict[str,float]) -> float:
    return sum(abs(q*prices[s]) for s,q in positions.items() if s in prices)


def net_exposure(positions: dict[str,float], prices: dict[str,float]) -> float:
    return sum(q*prices[s] for s,q in positions.items() if s in prices)
