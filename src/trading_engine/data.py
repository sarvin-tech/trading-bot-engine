from __future__ import annotations

import csv
import itertools
from datetime import datetime, timezone
from pathlib import Path

from .models import Bar

REQUIRED = ("time", "open", "high", "low", "close", "volume")


def _parse_time(raw: str) -> datetime:
    raw = raw.strip()
    if raw.isdigit():  # unix seconds or milliseconds
        value = int(raw)
        if value > 10**11:
            value //= 1000
        return datetime.fromtimestamp(value, tz=timezone.utc).replace(tzinfo=None)
    return datetime.fromisoformat(raw)


def load_csv(path: str | Path) -> list[Bar]:
    """Load OHLCV bars from a CSV with a header row.

    Expected columns: time, open, high, low, close, volume. Bars are sorted by time
    and duplicate timestamps are rejected, because they silently break backtests.
    """
    bars: list[Bar] = []
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        header = [h.strip().lower() for h in (reader.fieldnames or [])]
        missing = [c for c in REQUIRED if c not in header]
        if missing:
            raise ValueError(f"CSV is missing columns: {', '.join(missing)}")
        for line_no, row in enumerate(reader, start=2):
            row = {k.strip().lower(): v for k, v in row.items()}
            try:
                bar = Bar(
                    time=_parse_time(row["time"]),
                    open=float(row["open"]),
                    high=float(row["high"]),
                    low=float(row["low"]),
                    close=float(row["close"]),
                    volume=float(row["volume"]),
                )
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Bad row at line {line_no}: {exc}") from exc
            if bar.high < bar.low:
                raise ValueError(f"High below low at line {line_no}")
            bars.append(bar)
    bars.sort(key=lambda b: b.time)
    for prev, cur in itertools.pairwise(bars):
        if prev.time == cur.time:
            raise ValueError(f"Duplicate timestamp {cur.time.isoformat()}")
    return bars
