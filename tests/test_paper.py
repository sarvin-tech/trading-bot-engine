from unittest.mock import MagicMock

from trading_engine.backtest import CostModel
from trading_engine.exchanges import CcxtMarketData, ReplayMarketData
from trading_engine.models import Signal
from trading_engine.paper import PaperTrader
from trading_engine.risk import RiskLimits
from trading_engine.strategies.base import Strategy


class Scripted(Strategy):
    def __init__(self, plan):
        self.plan = plan

    def on_bar(self, history, in_position):
        return self.plan.get(len(history) - 1, Signal.HOLD)


def test_paper_loop_on_replay(bars_factory):
    bars = bars_factory([100, 100, 110, 120, 120])
    events = []
    trader = PaperTrader(
        Scripted({1: Signal.BUY, 3: Signal.SELL}),
        ReplayMarketData(bars),
        starting_cash=1000,
        costs=CostModel(0, 0),
        on_event=events.append,
    )
    acct = trader.run(max_steps=10)
    assert len(acct.trades) == 1
    assert acct.cash == 1200
    assert any("PAPER BUY" in e for e in events)


def test_paper_step_ignores_repeated_bar(bars_factory):
    data = ReplayMarketData(bars_factory([1, 2, 3]))
    trader = PaperTrader(Scripted({}), data, on_event=lambda _: None)
    assert trader.step() is Signal.HOLD
    assert trader.step() is None


def test_paper_respects_trade_cap(bars_factory):
    bars = bars_factory([100] * 4)
    events = []
    trader = PaperTrader(
        Scripted({1: Signal.BUY}),
        ReplayMarketData(bars),
        risk=RiskLimits(max_trades_per_day=0, max_daily_loss_pct=0.0001),
        on_event=events.append,
    )
    trader._day_start_equity = 1e9  # pretend the day already lost money
    trader._day = bars[1].time.date()
    trader.data.advance()
    trader.step()
    assert trader.account.qty == 0
    assert any("blocked" in e for e in events)


def test_ccxt_adapter_with_mocked_client():
    client = MagicMock()
    client.fetch_ohlcv.return_value = [
        [1704067200000, 1, 2, 0.5, 1.5, 10],
        [1704070800000, 1.5, 2, 1, 1.8, 12],
        [1704074400000, 1.8, 2, 1, 1.9, 3],  # still forming, dropped
    ]
    data = CcxtMarketData(client=client)
    bars = data.fetch_bars("BTC/USDT", "1h", 2)
    client.fetch_ohlcv.assert_called_once_with("BTC/USDT", timeframe="1h", limit=3)
    assert [b.close for b in bars] == [1.5, 1.8]


def test_ccxt_adapter_drives_paper_trader():
    client = MagicMock()
    client.fetch_ohlcv.return_value = [
        [1704067200000 + i * 3600000, 1, 1, 1, 1, 1] for i in range(5)
    ]
    sleeps = []
    trader = PaperTrader(Scripted({}), CcxtMarketData(client=client), on_event=lambda _: None)
    trader.run(poll_seconds=0.01, max_steps=3, sleep=sleeps.append)
    assert sleeps == [0.01, 0.01, 0.01]
