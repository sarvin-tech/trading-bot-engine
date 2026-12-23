from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .backtest import Backtester, CostModel
from .data import load_csv
from .exchanges import CcxtMarketData, ReplayMarketData
from .paper import PaperTrader
from .risk import RiskLimits
from .strategies import REGISTRY, RsiMeanReversion, SmaCrossover

DISCLAIMER = "Educational tool. Past results do not predict future results. Not financial advice."


def build_strategy(args: argparse.Namespace):
    if args.strategy == SmaCrossover.name:
        return SmaCrossover(fast=args.fast, slow=args.slow)
    return RsiMeanReversion(period=args.rsi_period, oversold=args.oversold, exit_level=args.exit)


def add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--strategy", choices=sorted(REGISTRY), default=SmaCrossover.name)
    p.add_argument("--fast", type=int, default=10)
    p.add_argument("--slow", type=int, default=30)
    p.add_argument("--rsi-period", type=int, default=14)
    p.add_argument("--oversold", type=float, default=30)
    p.add_argument("--exit", type=float, default=55)
    p.add_argument("--cash", type=float, default=10_000)
    p.add_argument("--fee", type=float, default=0.001, help="fee rate per side, 0.001 = 0.1%%")
    p.add_argument("--slippage-bps", type=float, default=5)
    p.add_argument("--max-position", type=float, default=1.0)
    p.add_argument("--stop-loss", type=float, default=0.0)
    p.add_argument("--max-daily-loss", type=float, default=0.0)
    p.add_argument("--max-trades-per-day", type=int, default=0)


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tbe", description="Backtest and paper-trade strategies.")
    sub = parser.add_subparsers(dest="command", required=True)

    bt = sub.add_parser("backtest", help="run a strategy over a CSV of OHLCV bars")
    bt.add_argument("csv")
    bt.add_argument("--json", action="store_true", help="print metrics as JSON")
    bt.add_argument("--show-trades", action="store_true")
    add_common(bt)

    pp = sub.add_parser("paper", help="paper-trade (simulated fills only)")
    src = pp.add_mutually_exclusive_group(required=True)
    src.add_argument("--replay", metavar="CSV", help="replay bars from a CSV")
    src.add_argument("--exchange", help="ccxt exchange id for public market data")
    pp.add_argument(
        "--symbol",
        default=None,
        help="market symbol (default: BTC/USDT live, the CSV name on replay)",
    )
    pp.add_argument("--timeframe", default="1h")
    pp.add_argument("--poll", type=float, default=60)
    pp.add_argument("--max-steps", type=int, default=None)
    add_common(pp)
    return parser


def _risk(args) -> RiskLimits:
    return RiskLimits(
        max_position_pct=args.max_position,
        stop_loss_pct=args.stop_loss,
        max_daily_loss_pct=args.max_daily_loss,
        max_trades_per_day=args.max_trades_per_day,
    )


def main(argv: list[str] | None = None) -> int:
    args = make_parser().parse_args(argv)
    costs = CostModel(fee_rate=args.fee, slippage_bps=args.slippage_bps)
    strategy = build_strategy(args)

    if args.command == "backtest":
        bars = load_csv(args.csv)
        result = Backtester(strategy, args.cash, costs, _risk(args)).run(bars)
        if args.json:
            print(json.dumps(result.metrics.as_dict(), indent=2))
            return 0
        mt = result.metrics
        print(f"Strategy      {strategy.name}")
        print(f"Bars          {len(bars)}  ({bars[0].time.date()} -> {bars[-1].time.date()})")
        print(f"Final equity  {result.equity[-1]:,.2f}  (start {args.cash:,.2f})")
        print(f"Total return  {mt.total_return:+.2%}")
        print(f"CAGR          {mt.cagr:+.2%}")
        print(f"Max drawdown  {-mt.max_drawdown:.2%}")
        print(f"Sharpe        {mt.sharpe:.2f}")
        print(f"Win rate      {mt.win_rate:.0%}  over {mt.trades} trades")
        if args.show_trades:
            for line in result.log:
                print("  " + line)
        print(DISCLAIMER)
        return 0

    data = (
        ReplayMarketData(load_csv(args.replay), start=1)
        if args.replay
        else CcxtMarketData(args.exchange)
    )
    if args.symbol is None:
        args.symbol = Path(args.replay).stem if args.replay else "BTC/USDT"
    trader = PaperTrader(strategy, data, args.symbol, args.timeframe, args.cash, costs, _risk(args))
    print(f"Paper trading {args.symbol} with {strategy.name}. No real orders are sent.")
    acct = trader.run(poll_seconds=args.poll, max_steps=args.max_steps)
    last = data.fetch_bars(args.symbol, args.timeframe, 1)[-1].close
    print(
        f"Closed trades {len(acct.trades)}, open qty {acct.qty:.6f}, equity {acct.equity(last):,.2f}"
    )
    print(DISCLAIMER)
    return 0


if __name__ == "__main__":
    sys.exit(main())
