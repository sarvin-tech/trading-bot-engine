from __future__ import annotations

from collections.abc import Sequence

from ..indicators import rsi
from ..models import Bar, Signal
from .base import Strategy


class RsiMeanReversion(Strategy):
    """Buy when RSI drops below `oversold`, exit when it climbs above `exit_level`."""

    name = "rsi-reversion"

    def __init__(self, period: int = 14, oversold: float = 30, exit_level: float = 55) -> None:
        if not 0 < oversold < exit_level < 100:
            raise ValueError("need 0 < oversold < exit_level < 100")
        self.period, self.oversold, self.exit_level = period, oversold, exit_level

    def warmup(self) -> int:
        return self.period + 1

    def on_bar(self, history: Sequence[Bar], in_position: bool) -> Signal:
        value = rsi([b.close for b in history], self.period)
        if value is None:
            return Signal.HOLD
        if not in_position and value < self.oversold:
            return Signal.BUY
        if in_position and value > self.exit_level:
            return Signal.SELL
        return Signal.HOLD
