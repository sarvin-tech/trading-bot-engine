from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from ..models import Bar
from .base import MarketData


class CcxtMarketData(MarketData):
    """Public OHLCV data through ccxt (optional dependency: pip install '.[ccxt]').

    Only public endpoints are used. The adapter takes no API keys on purpose: this
    project places paper orders only, so it never needs trading or withdrawal rights.
    """

    def __init__(self, exchange_id: str = "binance", client: Any | None = None) -> None:
        if client is None:
            try:
                import ccxt  # type: ignore
            except ImportError as exc:  # pragma: no cover - depends on env
                raise RuntimeError("ccxt is not installed; run: pip install '.[ccxt]'") from exc
            client = getattr(ccxt, exchange_id)({"enableRateLimit": True})
        self.client = client

    def fetch_bars(self, symbol: str, timeframe: str, limit: int) -> list[Bar]:
        # ask for one extra bar and drop the last one, which is still forming
        rows = self.client.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit + 1)
        bars = [
            Bar(
                time=datetime.fromtimestamp(r[0] / 1000, tz=timezone.utc).replace(tzinfo=None),
                open=float(r[1]),
                high=float(r[2]),
                low=float(r[3]),
                close=float(r[4]),
                volume=float(r[5]),
            )
            for r in rows
        ]
        return bars[:-1][-limit:]
