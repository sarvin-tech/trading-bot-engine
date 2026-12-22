import pytest

from trading_engine.risk import RiskLimits


def test_validation():
    with pytest.raises(ValueError):
        RiskLimits(max_position_pct=0)
    with pytest.raises(ValueError):
        RiskLimits(stop_loss_pct=1.5)


def test_daily_limits():
    r = RiskLimits(max_daily_loss_pct=0.05, max_trades_per_day=2)
    assert r.can_open(1000, 990, 0)
    assert not r.can_open(1000, 940, 0)
    assert not r.can_open(1000, 1000, 2)
