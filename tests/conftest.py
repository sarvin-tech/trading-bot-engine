from datetime import datetime, timedelta

import pytest

from trading_engine.models import Bar


def make_bars(closes, start=datetime(2024, 1, 1), step=timedelta(days=1), spread=0.0):
    bars = []
    prev = closes[0]
    for i, c in enumerate(closes):
        o = prev
        bars.append(Bar(start + step * i, o, max(o, c) + spread, min(o, c) - spread, c, 1.0))
        prev = c
    return bars


@pytest.fixture
def bars_factory():
    return make_bars
