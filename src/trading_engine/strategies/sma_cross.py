from __future__ import annotations

from collections.abc import Sequence

from ..indicators import sma
from ..models import Bar, Signal
from .base import Strategy


class SmaCrossover(Strategy):
    """Buy when the fast SMA crosses above the slow SMA, sell on the cross back down."""

    name = "sma-cross"

    def __init__(self, fast: int = 10, slow: int = 30) -> None:
        if fast >= slow:
            raise ValueError("fast period must be shorter than slow period")
        self.fast, self.slow = fast, slow

    def warmup(self) -> int:
        return self.slow + 1

    def on_bar(self, history: Sequence[Bar], in_position: bool) -> Signal:
        if len(history) < self.slow + 1:
            return Signal.HOLD
        closes = [b.close for b in history]
        fast_now, slow_now = sma(closes, self.fast), sma(closes, self.slow)
        fast_prev, slow_prev = sma(closes[:-1], self.fast), sma(closes[:-1], self.slow)
        crossed_up = fast_prev <= slow_prev and fast_now > slow_now
        crossed_down = fast_prev >= slow_prev and fast_now < slow_now
        if crossed_up and not in_position:
            return Signal.BUY
        if crossed_down and in_position:
            return Signal.SELL
        return Signal.HOLD
