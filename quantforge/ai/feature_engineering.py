"""Past-only features aligned to the bar at each timestamp."""
from quantforge.core.data_models import Bar


def features(bars: list[Bar], windows: tuple[int,...]=(5,20)) -> list[dict[str,float|str]]:
    if any(b.timestamp<=a.timestamp for a,b in zip(bars,bars[1:])): raise ValueError("bars must be chronological")
    rows=[]
    for i,bar in enumerate(bars):
        row: dict[str,float|str]={"timestamp":bar.timestamp.isoformat(),"symbol":bar.symbol,"close":bar.close,
                                 "volume":bar.volume,"return_1":0.0 if i==0 else bar.close/bars[i-1].close-1}
        for window in windows:
            if window<=0: raise ValueError("feature windows must be positive")
            history=[b.close for b in bars[max(0,i-window+1):i+1]]
            row[f"sma_{window}"]=sum(history)/len(history)
            row[f"momentum_{window}"]=bar.close/history[0]-1
        rows.append(row)
    return rows


def next_return_labels(bars: list[Bar]) -> list[float|None]:
    return [bars[i+1].close/bars[i].close-1 if i+1<len(bars) else None for i in range(len(bars))]
