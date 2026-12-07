"""Chronological train/test windows; data is never shuffled."""
from collections.abc import Iterator, Sequence


def walk_forward(values: Sequence, train_size: int, test_size: int, step: int | None = None) -> Iterator[tuple[Sequence,Sequence]]:
    if train_size<=0 or test_size<=0 or (step is not None and step<=0): raise ValueError("window sizes and step must be positive")
    stride=step or test_size
    start=0
    while start+train_size+test_size<=len(values):
        split=start+train_size
        yield values[start:split],values[split:split+test_size]
        start+=stride
