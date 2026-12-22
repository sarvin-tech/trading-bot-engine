import pytest

from trading_engine.indicators import rsi, sma


def test_sma_basic():
    assert sma([1, 2, 3, 4], 2) == 3.5
    assert sma([1, 2], 3) is None


def test_sma_rejects_bad_period():
    with pytest.raises(ValueError):
        sma([1, 2], 0)


def test_rsi_extremes():
    assert rsi(list(range(1, 30)), 14) == 100.0
    assert rsi(list(range(30, 1, -1)), 14) == pytest.approx(0.0)
    assert rsi([5] * 20, 14) == 50.0
    assert rsi([1, 2, 3], 14) is None


def test_rsi_known_value():
    # alternating +1/-1 moves give equal average gain and loss
    values = [10 + (i % 2) for i in range(40)]
    assert rsi(values, 14) == pytest.approx(50.0, abs=5)
