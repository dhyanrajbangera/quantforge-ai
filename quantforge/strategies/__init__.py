"""Composable strategy interfaces and examples."""
from quantforge.strategies.base_strategy import Strategy, Signal
from quantforge.strategies.momentum import MomentumStrategy
from quantforge.strategies.mean_reversion import MeanReversionStrategy

__all__ = ["Strategy", "Signal", "MomentumStrategy", "MeanReversionStrategy"]
