import json
from pathlib import Path

from trading_engine.cli import main

SAMPLE = str(Path(__file__).parent.parent / "data" / "sample_ohlcv_1d.csv")


def test_cli_backtest_text(capsys):
    assert main(["backtest", SAMPLE, "--strategy", "rsi-reversion"]) == 0
    out = capsys.readouterr().out
    assert "Max drawdown" in out and "Not financial advice" in out


def test_cli_backtest_json(capsys):
    main(["backtest", SAMPLE, "--json", "--fast", "5", "--slow", "20"])
    data = json.loads(capsys.readouterr().out)
    assert set(data) == {"total_return", "cagr", "max_drawdown", "sharpe", "win_rate", "trades"}


def test_cli_paper_replay(capsys):
    assert main(["paper", "--replay", SAMPLE, "--max-steps", "200"]) == 0
    assert "No real orders are sent" in capsys.readouterr().out


def test_cli_paper_replay_labels_with_csv_name(capsys):
    assert main(["paper", "--replay", SAMPLE, "--max-steps", "50"]) == 0
    out = capsys.readouterr().out
    assert "Paper trading sample_ohlcv_1d" in out
    assert "BTC/USDT" not in out
