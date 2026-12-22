from __future__ import annotations

import itertools
import math
from collections.abc import Sequence
from dataclasses import asdict, dataclass

from .models import Trade


@dataclass(frozen=True)
class Metrics:
    total_return: float
    cagr: float
    max_drawdown: float
    sharpe: float
    win_rate: float
    trades: int

    def as_dict(self) -> dict:
        return asdict(self)


def max_drawdown(equity: Sequence[float]) -> float:
    """Largest peak-to-trough fall, as a positive fraction (0.25 = -25%)."""
    peak, worst = -math.inf, 0.0
    for value in equity:
        peak = max(peak, value)
        if peak > 0:
            worst = max(worst, (peak - value) / peak)
    return worst


def cagr(start: float, end: float, years: float) -> float:
    if start <= 0 or years <= 0:
        return 0.0
    if end <= 0:
        return -1.0
    return (end / start) ** (1 / years) - 1


def sharpe(equity: Sequence[float], periods_per_year: float, risk_free: float = 0.0) -> float:
    """Annualised Sharpe ratio from per-bar returns of the equity curve."""
    if len(equity) < 3:
        return 0.0
    rets = [b / a - 1 for a, b in itertools.pairwise(equity) if a > 0]
    if len(rets) < 2:
        return 0.0
    rf = risk_free / periods_per_year
    excess = [r - rf for r in rets]
    mean = sum(excess) / len(excess)
    var = sum((r - mean) ** 2 for r in excess) / (len(excess) - 1)
    std = math.sqrt(var)
    if std == 0:
        return 0.0
    return mean / std * math.sqrt(periods_per_year)


def win_rate(trades: Sequence[Trade]) -> float:
    if not trades:
        return 0.0
    return sum(1 for t in trades if t.pnl > 0) / len(trades)


def compute(
    equity: Sequence[float], trades: Sequence[Trade], years: float, periods_per_year: float
) -> Metrics:
    start, end = equity[0], equity[-1]
    return Metrics(
        total_return=end / start - 1 if start else 0.0,
        cagr=cagr(start, end, years),
        max_drawdown=max_drawdown(equity),
        sharpe=sharpe(equity, periods_per_year),
        win_rate=win_rate(trades),
        trades=len(trades),
    )
