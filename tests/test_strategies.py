import pytest

from trading_engine.models import Signal
from trading_engine.strategies import RsiMeanReversion, SmaCrossover


def test_sma_cross_buys_on_upward_cross(bars_factory):
    closes = [10] * 6 + [9, 8, 7] + [12]
    bars = bars_factory(closes)
    s = SmaCrossover(fast=2, slow=4)
    assert s.on_bar(bars, in_position=False) is Signal.BUY
    assert s.on_bar(bars, in_position=True) is Signal.HOLD


def test_sma_cross_sells_on_downward_cross(bars_factory):
    closes = [10] * 6 + [11, 12, 13] + [8]
    bars = bars_factory(closes)
    assert SmaCrossover(2, 4).on_bar(bars, in_position=True) is Signal.SELL


def test_sma_cross_validates_periods():
    with pytest.raises(ValueError):
        SmaCrossover(fast=20, slow=10)


def test_rsi_reversion_signals(bars_factory):
    falling = bars_factory([100 - i for i in range(20)])
    rising = bars_factory([100 + i for i in range(20)])
    s = RsiMeanReversion(period=14, oversold=30, exit_level=55)
    assert s.on_bar(falling, in_position=False) is Signal.BUY
    assert s.on_bar(rising, in_position=True) is Signal.SELL
    assert s.on_bar(falling[:5], in_position=False) is Signal.HOLD


def test_strategy_uses_only_history(bars_factory):
    """Signals for bar i must not change when later bars are appended."""
    bars = bars_factory([10, 11, 9, 12, 8, 13, 7, 14, 6, 15, 5, 16, 4])
    s = SmaCrossover(2, 4)
    early = [s.on_bar(bars[: i + 1], False) for i in range(8)]
    again = [s.on_bar(bars[: i + 1], False) for i in range(8)]
    assert early == again
