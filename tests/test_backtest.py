import pytest

from trading_engine.backtest import Backtester, CostModel
from trading_engine.models import Bar, Signal
from trading_engine.risk import RiskLimits
from trading_engine.strategies.base import Strategy


class Scripted(Strategy):
    """Emits a pre-set signal for given bar indexes."""

    def __init__(self, plan):
        self.plan = plan

    def on_bar(self, history, in_position):
        return self.plan.get(len(history) - 1, Signal.HOLD)


def test_fills_at_next_open_without_costs(bars_factory):
    bars = bars_factory([100, 100, 110, 120, 120])
    bt = Backtester(Scripted({0: Signal.BUY, 2: Signal.SELL}), 1000, CostModel(0, 0))
    r = bt.run(bars)
    t = r.trades[0]
    assert t.entry_price == bars[1].open == 100
    assert t.exit_price == bars[3].open == 110
    assert r.equity[-1] == pytest.approx(1100)
    assert r.metrics.trades == 1
    assert r.metrics.win_rate == 1.0


def test_fees_and_slippage_reduce_result(bars_factory):
    bars = bars_factory([100, 100, 110, 120, 120])
    plan = {0: Signal.BUY, 2: Signal.SELL}
    free = Backtester(Scripted(plan), 1000, CostModel(0, 0)).run(bars)
    costly = Backtester(Scripted(plan), 1000, CostModel(0.001, 10)).run(bars)
    assert costly.equity[-1] < free.equity[-1]
    assert costly.trades[0].fees > 0


def test_stop_loss_triggers(bars_factory):
    bars = bars_factory([100, 100, 80, 85, 90])
    r = Backtester(
        Scripted({0: Signal.BUY}), 1000, CostModel(0, 0), RiskLimits(stop_loss_pct=0.1)
    ).run(bars)
    assert len(r.trades) == 1
    assert r.trades[0].exit_price == pytest.approx(90)
    assert r.equity[-1] == pytest.approx(900)


def test_position_sizing_limit(bars_factory):
    bars = bars_factory([100, 100, 100])
    r = Backtester(
        Scripted({0: Signal.BUY}), 1000, CostModel(0, 0), RiskLimits(max_position_pct=0.5)
    ).run(bars)
    assert r.trades[0].qty == pytest.approx(5)


def test_open_position_closed_at_end(bars_factory):
    r = Backtester(Scripted({0: Signal.BUY}), 1000, CostModel(0, 0)).run(
        bars_factory([100, 100, 150])
    )
    assert r.trades and r.equity[-1] == pytest.approx(1500)


def test_needs_two_bars(bars_factory):
    with pytest.raises(ValueError):
        Backtester(Scripted({})).run(bars_factory([1]))


def test_sample_csv_runs():
    from pathlib import Path

    from trading_engine.data import load_csv
    from trading_engine.strategies import SmaCrossover

    bars = load_csv(Path(__file__).parent.parent / "data" / "sample_ohlcv_1d.csv")
    r = Backtester(SmaCrossover(10, 30)).run(bars)
    assert len(r.equity) == len(bars)
    assert 0 <= r.metrics.max_drawdown < 1
    assert r.metrics.trades > 0
    assert isinstance(bars[0], Bar)
