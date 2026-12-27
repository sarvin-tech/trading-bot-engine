# trading-bot-engine

[![CI](https://github.com/sarvin-tech/trading-bot-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/sarvin-tech/trading-bot-engine/actions/workflows/ci.yml)

A small, readable Python engine for **backtesting** and **paper trading** rule-based
strategies. It is built for learning how a strategy behaves once fees, slippage and
risk limits are part of the picture.

> **Educational project.** It does not place real orders, it does not ask for exchange
> API keys, and nothing here is financial advice. Backtest results on past (or, in this
> repo, synthetic) data say nothing about future returns.

## What it does

- **Strategy interface**: one method, `on_bar(history, in_position) -> Signal`.
- **Two example strategies**: SMA crossover and RSI mean reversion.
- **CSV backtester**: decides on a bar's close, fills at the next bar's open
  (no look-ahead), with per-side fees and slippage.
- **Metrics**: total return, CAGR, max drawdown, annualised Sharpe, win rate.
- **Risk limits**: position size cap, stop loss, max daily loss, max trades per day.
- **Paper-trading loop** with a pluggable market-data adapter: CSV replay, or public
  OHLCV through [ccxt](https://github.com/ccxt/ccxt) (optional, mocked in tests).
- **CLI** (`tbe`) and a pytest suite.
- No runtime dependencies beyond the standard library.

## Example output

The sample file `data/sample_ohlcv_1d.csv` is a **synthetic, seeded random walk**
(`scripts/make_sample_data.py`), not real market data. Running both strategies on it:

```text
$ tbe backtest data/sample_ohlcv_1d.csv
Strategy      sma-cross
Bars          730  (2022-01-01 -> 2023-12-31)
Final equity  16,293.60  (start 10,000.00)
Total return  +62.94%
CAGR          +27.71%
Max drawdown  -28.73%
Sharpe        0.94
Win rate      54%  over 13 trades
Educational tool. Past results do not predict future results. Not financial advice.

$ tbe backtest data/sample_ohlcv_1d.csv --strategy rsi-reversion --stop-loss 0.08 --max-position 0.5
Strategy      rsi-reversion
Bars          730  (2022-01-01 -> 2023-12-31)
Final equity  8,739.82  (start 10,000.00)
Total return  -12.60%
CAGR          -6.53%
Max drawdown  -20.55%
Sharpe        -0.67
Win rate      36%  over 11 trades
Educational tool. Past results do not predict future results. Not financial advice.
```

Paper trading replays the same CSV bar by bar through the live loop (simulated fills only):

```text
$ tbe paper --replay data/sample_ohlcv_1d.csv --strategy rsi-reversion
Paper trading sample_ohlcv_1d with rsi-reversion. No real orders are sent.
2022-01-19T00:00:00 PAPER BUY 115.074536 sample_ohlcv_1d @ 86.81
2022-02-11T00:00:00 PAPER SELL 115.074536 sample_ohlcv_1d @ 90.01 (signal)
2022-12-09T00:00:00 PAPER BUY 88.139286 sample_ohlcv_1d @ 117.29
2023-01-02T00:00:00 PAPER SELL 88.139286 sample_ohlcv_1d @ 128.69 (signal)
2023-06-15T00:00:00 PAPER BUY 77.413207 sample_ohlcv_1d @ 146.22
2023-08-04T00:00:00 PAPER SELL 77.413207 sample_ohlcv_1d @ 112.15 (signal)
2023-12-02T00:00:00 PAPER BUY 79.062584 sample_ohlcv_1d @ 109.59
Closed trades 3, open qty 79.062584, equity 7,344.91
Educational tool. Past results do not predict future results. Not financial advice.
```

All three runs above are copied from real output of the current code.

Same data, opposite outcomes. That is the point of a backtester: to show how much a
result depends on the rules, the costs and the data you happened to pick.

## Quickstart

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# backtest
tbe backtest data/sample_ohlcv_1d.csv --strategy sma-cross --fast 10 --slow 30
tbe backtest data/sample_ohlcv_1d.csv --json
tbe backtest data/sample_ohlcv_1d.csv --show-trades --fee 0.001 --slippage-bps 5

# paper trade by replaying a CSV bar by bar
tbe paper --replay data/sample_ohlcv_1d.csv --strategy rsi-reversion

# paper trade on public market data (needs: pip install -e ".[ccxt]")
tbe paper --exchange binance --symbol BTC/USDT --timeframe 1h --poll 60
```

Your own CSV needs a header with `time,open,high,low,close,volume`. `time` can be ISO
dates/datetimes or unix seconds/milliseconds.

### Writing a strategy

```python
from trading_engine.models import Signal
from trading_engine.strategies.base import Strategy


class BuyTheDip(Strategy):
    name = "buy-the-dip"

    def on_bar(self, history, in_position):
        last, prev = history[-1].close, history[-2].close if len(history) > 1 else None
        if prev and not in_position and last < prev * 0.95:
            return Signal.BUY
        if in_position and last > prev:
            return Signal.SELL
        return Signal.HOLD
```

## Architecture

```mermaid
flowchart LR
    CSV[CSV file] --> Loader[data.load_csv]
    Loader --> BT[Backtester]
    Ex[ccxt public OHLCV] --> MD[MarketData adapter]
    Replay[CSV replay] --> MD
    MD --> PT[PaperTrader loop]
    Strat[Strategy.on_bar] --> BT
    Strat --> PT
    Risk[RiskLimits] --> BT
    Risk --> PT
    Cost[CostModel: fees + slippage] --> BT
    Cost --> PT
    BT --> Metrics[metrics: CAGR, drawdown, Sharpe, win rate]
    PT --> Log[paper fills + equity]
```

```text
src/trading_engine/
  models.py        Bar, Trade, Signal
  data.py          CSV loader with validation (missing columns, bad rows, duplicates)
  indicators.py    SMA, Wilder RSI
  strategies/      Strategy base class, SmaCrossover, RsiMeanReversion
  backtest.py      Backtester + CostModel (fees, slippage)
  risk.py          RiskLimits (sizing, stop loss, daily loss, trade cap)
  metrics.py       CAGR, max drawdown, Sharpe, win rate
  exchanges/       MarketData interface, CSV replay, ccxt public-data adapter
  paper.py         PaperTrader: live loop with simulated fills
  cli.py           `tbe backtest` / `tbe paper`
```

Design choices:

- **Long only, one position at a time.** Easy to reason about; enough to compare ideas.
- **Next-bar fills.** A signal from bar *t* fills at the open of bar *t+1*.
- **Read-only exchange access.** Adapters only implement `fetch_bars`. There is no
  order-placing code path, so there is nothing to misuse with a trading or withdrawal key.

## Tests

```bash
pytest -q      # 37 tests
ruff check .
```

Tests cover indicators, both strategies, fills/fees/slippage, stop loss and sizing,
metrics, CSV validation, the paper loop on replayed data, the ccxt adapter with a
mocked client, and the CLI.

## License

MIT, see [LICENSE](LICENSE).

---
Built by [Sarvin Behyad](https://sarvinbehyad.com) · [ASAMENTIS](https://asamentis.com)
