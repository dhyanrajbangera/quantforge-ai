"""Pairwise correlation and sample covariance matrices."""
from collections.abc import Mapping, Sequence
from quantforge.quant.statistics import correlation


def correlation_matrix(series: Mapping[str, Sequence[float]]) -> dict[str, dict[str, float]]:
    names=list(series)
    if any(len(series[a]) != len(series[b]) for a in names for b in names):
        raise ValueError("all series must have equal length")
    return {a:{b:correlation(series[a],series[b]) for b in names} for a in names}


def covariance_matrix(series: Mapping[str, Sequence[float]]) -> dict[str, dict[str, float]]:
    from statistics import mean
    names=list(series); out={}
    if not names or any(len(series[a]) != len(series[names[0]]) for a in names) or len(series[names[0]]) < 2:
        raise ValueError("provide equal series of at least two observations")
    for a in names:
        out[a]={}
        for b in names:
            out[a][b]=sum((x-mean(series[a]))*(y-mean(series[b])) for x,y in zip(series[a],series[b]))/(len(series[a])-1)
    return out
