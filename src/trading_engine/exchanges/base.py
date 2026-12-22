from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import Bar


class MarketData(ABC):
    """Read-only market data source. Adapters never need API keys for this."""

    @abstractmethod
    def fetch_bars(self, symbol: str, timeframe: str, limit: int) -> list[Bar]:
        """Return the most recent closed bars, oldest first."""
