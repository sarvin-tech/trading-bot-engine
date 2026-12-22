from __future__ import annotations

from collections.abc import Sequence

from ..models import Bar
from .base import MarketData


class ReplayMarketData(MarketData):
    """Replays a fixed list of bars one step at a time. Used for tests and demos."""

    def __init__(self, bars: Sequence[Bar], start: int = 1) -> None:
        if not bars:
            raise ValueError("no bars to replay")
        self._bars = list(bars)
        self._cursor = max(1, min(start, len(self._bars)))

    @property
    def exhausted(self) -> bool:
        return self._cursor >= len(self._bars)

    def advance(self) -> None:
        if not self.exhausted:
            self._cursor += 1

    def fetch_bars(self, symbol: str, timeframe: str, limit: int) -> list[Bar]:
        visible = self._bars[: self._cursor]
        return visible[-limit:]
