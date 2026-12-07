"""Local CSV OHLCV loading with strict chronological and schema checks."""

import csv
from datetime import datetime, timezone
from pathlib import Path

from quantforge.core.data_models import Bar


def load_ohlcv_csv(path: str | Path, symbol: str) -> list[Bar]:
    """Read a CSV with timestamp,open,high,low,close,volume columns (ISO timestamps)."""
    bars: list[Bar] = []
    with Path(path).open(newline="", encoding="utf-8-sig") as stream:
        reader = csv.DictReader(stream)
        required = {"timestamp", "open", "high", "low", "close", "volume"}
        if not reader.fieldnames or not required.issubset(reader.fieldnames):
            raise ValueError(f"CSV must include columns: {', '.join(sorted(required))}")
        for line, row in enumerate(reader, start=2):
            try:
                timestamp = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00"))
                if timestamp.tzinfo is None:
                    timestamp = timestamp.replace(tzinfo=timezone.utc)
                bars.append(Bar(symbol, timestamp, *(float(row[k]) for k in
                    ("open", "high", "low", "close", "volume"))))
            except (ValueError, TypeError, KeyError, AttributeError) as exc:
                raise ValueError(f"Invalid OHLCV record on line {line}: {exc}") from exc
    if any(right.timestamp <= left.timestamp for left, right in zip(bars, bars[1:])):
        raise ValueError("timestamps must be strictly increasing")
    return bars
