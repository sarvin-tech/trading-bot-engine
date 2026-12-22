import pytest

from trading_engine.metrics import cagr, max_drawdown, sharpe, win_rate


def test_max_drawdown():
    assert max_drawdown([100, 120, 90, 130, 65]) == pytest.approx(0.5)
    assert max_drawdown([1, 2, 3]) == 0


def test_cagr_doubles_in_one_year():
    assert cagr(100, 200, 1) == pytest.approx(1.0)
    assert cagr(100, 121, 2) == pytest.approx(0.1)
    assert cagr(100, 0, 1) == -1.0


def test_sharpe_flat_and_positive():
    assert sharpe([100] * 10, 252) == 0.0
    curve = [100 * (1.01 if i % 2 else 1.0) ** i for i in range(30)]
    assert sharpe(curve, 252) > 0


def test_win_rate_empty():
    assert win_rate([]) == 0.0
