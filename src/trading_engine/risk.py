from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RiskLimits:
    """Guard rails applied before any order is placed.

    max_position_pct: share of equity one position may use (0-1).
    stop_loss_pct:    close a position when price falls this far below entry (0 = off).
    max_daily_loss_pct: stop opening new positions after losing this much in a day (0 = off).
    max_trades_per_day: cap on entries per calendar day (0 = off).
    """

    max_position_pct: float = 1.0
    stop_loss_pct: float = 0.0
    max_daily_loss_pct: float = 0.0
    max_trades_per_day: int = 0

    def __post_init__(self) -> None:
        if not 0 < self.max_position_pct <= 1:
            raise ValueError("max_position_pct must be in (0, 1]")
        for name in ("stop_loss_pct", "max_daily_loss_pct"):
            if not 0 <= getattr(self, name) < 1:
                raise ValueError(f"{name} must be in [0, 1)")
        if self.max_trades_per_day < 0:
            raise ValueError("max_trades_per_day must be >= 0")

    def position_budget(self, equity: float) -> float:
        return equity * self.max_position_pct

    def stop_hit(self, entry_price: float, low: float) -> bool:
        return self.stop_loss_pct > 0 and low <= entry_price * (1 - self.stop_loss_pct)

    def stop_price(self, entry_price: float) -> float:
        return entry_price * (1 - self.stop_loss_pct)

    def can_open(self, day_start_equity: float, equity: float, trades_today: int) -> bool:
        if self.max_trades_per_day and trades_today >= self.max_trades_per_day:
            return False
        if self.max_daily_loss_pct and day_start_equity > 0:
            loss = (day_start_equity - equity) / day_start_equity
            if loss >= self.max_daily_loss_pct:
                return False
        return True
