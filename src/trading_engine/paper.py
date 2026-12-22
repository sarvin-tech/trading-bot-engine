from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

from .backtest import CostModel
from .exchanges.base import MarketData
from .models import Bar, Signal, Trade
from .risk import RiskLimits
from .strategies.base import Strategy


@dataclass
class PaperAccount:
    cash: float
    qty: float = 0.0
    entry_price: float = 0.0
    entry_time: datetime | None = None
    entry_fee: float = 0.0
    trades: list[Trade] = field(default_factory=list)

    def equity(self, price: float) -> float:
        return self.cash + self.qty * price


class PaperTrader:
    """Runs a strategy against live (or replayed) bars and simulates the fills.

    No real orders are ever sent: there is no code path here that talks to an
    exchange's trading API. Fills use the latest close plus the cost model.
    """

    def __init__(
        self,
        strategy: Strategy,
        data: MarketData,
        symbol: str = "BTC/USDT",
        timeframe: str = "1h",
        starting_cash: float = 10_000.0,
        costs: CostModel | None = None,
        risk: RiskLimits | None = None,
        lookback: int = 200,
        on_event: Callable[[str], None] = print,
    ) -> None:
        self.strategy, self.data = strategy, data
        self.symbol, self.timeframe = symbol, timeframe
        self.costs = costs or CostModel()
        self.risk = risk or RiskLimits()
        self.account = PaperAccount(cash=starting_cash)
        self.lookback = max(lookback, strategy.warmup() + 1)
        self.on_event = on_event
        self._last_bar_time: datetime | None = None
        self._day = None
        self._day_start_equity = starting_cash
        self._trades_today = 0

    def step(self) -> Signal | None:
        """Process the newest closed bar once. Returns the signal, or None if no new bar."""
        bars = self.data.fetch_bars(self.symbol, self.timeframe, self.lookback)
        if not bars or bars[-1].time == self._last_bar_time:
            return None
        bar = bars[-1]
        self._last_bar_time = bar.time
        acct = self.account

        if bar.time.date() != self._day:
            self._day = bar.time.date()
            self._day_start_equity = acct.equity(bar.close)
            self._trades_today = 0

        if acct.qty > 0 and self.risk.stop_hit(acct.entry_price, bar.low):
            self._sell(bar, self.risk.stop_price(acct.entry_price), "stop-loss")

        signal = self.strategy.on_bar(bars, in_position=acct.qty > 0)
        if signal is Signal.BUY and acct.qty == 0:
            if self.risk.can_open(
                self._day_start_equity, acct.equity(bar.close), self._trades_today
            ):
                self._buy(bar)
            else:
                self.on_event(f"{bar.time.isoformat()} BUY blocked by risk limits")
        elif signal is Signal.SELL and acct.qty > 0:
            self._sell(bar, bar.close, "signal")
        return signal

    def _buy(self, bar: Bar) -> None:
        acct = self.account
        fill = self.costs.buy_price(bar.close)
        qty = self.risk.position_budget(acct.cash) / (fill * (1 + self.costs.fee_rate))
        fee = self.costs.fee(fill * qty)
        acct.cash -= fill * qty + fee
        acct.qty, acct.entry_price, acct.entry_time, acct.entry_fee = qty, fill, bar.time, fee
        self._trades_today += 1
        self.on_event(f"{bar.time.isoformat()} PAPER BUY {qty:.6f} {self.symbol} @ {fill:.2f}")

    def _sell(self, bar: Bar, price: float, reason: str) -> None:
        acct = self.account
        fill = self.costs.sell_price(price)
        fee = self.costs.fee(fill * acct.qty)
        acct.cash += fill * acct.qty - fee
        acct.trades.append(
            Trade(acct.entry_time, bar.time, acct.entry_price, fill, acct.qty, acct.entry_fee + fee)
        )
        self.on_event(
            f"{bar.time.isoformat()} PAPER SELL {acct.qty:.6f} {self.symbol} @ {fill:.2f} ({reason})"
        )
        acct.qty = 0.0

    def run(
        self,
        poll_seconds: float = 60.0,
        max_steps: int | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> PaperAccount:
        steps = 0
        while max_steps is None or steps < max_steps:
            self.step()
            steps += 1
            advance = getattr(self.data, "advance", None)
            if callable(advance):
                if getattr(self.data, "exhausted", False):
                    break
                advance()
            else:
                sleep(poll_seconds)
        return self.account
