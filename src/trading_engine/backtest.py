from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime

from . import metrics as m
from .models import Bar, Signal, Trade
from .risk import RiskLimits
from .strategies.base import Strategy


@dataclass(frozen=True)
class CostModel:
    """fee_rate is charged on notional per side; slippage_bps moves fills against you."""

    fee_rate: float = 0.001
    slippage_bps: float = 5.0

    def buy_price(self, price: float) -> float:
        return price * (1 + self.slippage_bps / 10_000)

    def sell_price(self, price: float) -> float:
        return price * (1 - self.slippage_bps / 10_000)

    def fee(self, notional: float) -> float:
        return abs(notional) * self.fee_rate


@dataclass
class BacktestResult:
    equity: list[float]
    times: list[datetime]
    trades: list[Trade]
    metrics: m.Metrics
    log: list[str] = field(default_factory=list)


def _periods_per_year(bars: Sequence[Bar]) -> float:
    if len(bars) < 2:
        return 252.0
    seconds = (bars[-1].time - bars[0].time).total_seconds() / (len(bars) - 1)
    return 365.25 * 86_400 / seconds if seconds > 0 else 252.0


class Backtester:
    """Long-only, one-position-at-a-time backtester.

    Signals are decided on a bar's close and filled at the NEXT bar's open, which
    avoids the classic look-ahead bug of trading at a price you used to decide.
    """

    def __init__(
        self,
        strategy: Strategy,
        starting_cash: float = 10_000.0,
        costs: CostModel | None = None,
        risk: RiskLimits | None = None,
    ) -> None:
        if starting_cash <= 0:
            raise ValueError("starting_cash must be positive")
        self.strategy = strategy
        self.starting_cash = starting_cash
        self.costs = costs or CostModel()
        self.risk = risk or RiskLimits()

    def run(self, bars: Sequence[Bar]) -> BacktestResult:
        if len(bars) < 2:
            raise ValueError("need at least two bars")
        cash, qty = self.starting_cash, 0.0
        entry_price, entry_time, entry_fee = 0.0, None, 0.0
        pending: Signal = Signal.HOLD
        trades: list[Trade] = []
        equity: list[float] = []
        log: list[str] = []
        day, day_start_equity, trades_today = None, cash, 0

        def close(price: float, when: datetime, reason: str) -> None:
            nonlocal cash, qty
            fill = self.costs.sell_price(price)
            fee = self.costs.fee(fill * qty)
            cash += fill * qty - fee
            trades.append(Trade(entry_time, when, entry_price, fill, qty, entry_fee + fee))
            log.append(f"{when.isoformat()} SELL {qty:.6f} @ {fill:.2f} ({reason})")
            qty = 0.0

        for i, bar in enumerate(bars):
            if bar.time.date() != day:
                day = bar.time.date()
                day_start_equity = cash + qty * bar.open
                trades_today = 0

            # 1) fill the order decided on the previous bar, at this bar's open
            if pending is Signal.BUY and qty == 0:
                equity_now = cash
                if self.risk.can_open(day_start_equity, equity_now, trades_today):
                    fill = self.costs.buy_price(bar.open)
                    budget = self.risk.position_budget(cash)
                    q = budget / (fill * (1 + self.costs.fee_rate))
                    if q > 0:
                        entry_fee = self.costs.fee(fill * q)
                        cash -= fill * q + entry_fee
                        qty, entry_price, entry_time = q, fill, bar.time
                        trades_today += 1
                        log.append(f"{bar.time.isoformat()} BUY {q:.6f} @ {fill:.2f}")
            elif pending is Signal.SELL and qty > 0:
                close(bar.open, bar.time, "signal")
            pending = Signal.HOLD

            # 2) intrabar stop loss
            if qty > 0 and self.risk.stop_hit(entry_price, bar.low):
                stop = min(self.risk.stop_price(entry_price), bar.open)
                close(stop, bar.time, "stop-loss")

            equity.append(cash + qty * bar.close)

            # 3) decide on this bar's close (only history up to now)
            if i < len(bars) - 1:
                pending = self.strategy.on_bar(bars[: i + 1], in_position=qty > 0)

        if qty > 0:  # mark-to-market exit so the trade list is complete
            close(bars[-1].close, bars[-1].time, "end of data")
            equity[-1] = cash

        years = (bars[-1].time - bars[0].time).total_seconds() / (365.25 * 86_400)
        stats = m.compute(equity, trades, years, _periods_per_year(bars))
        return BacktestResult(equity, [b.time for b in bars], trades, stats, log)
