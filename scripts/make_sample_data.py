"""Generate data/sample_ohlcv_1d.csv: a synthetic, seeded random-walk price series.

The numbers are made up on purpose so the repo ships no third-party market data.
"""

import csv
import math
import random
from datetime import datetime, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "sample_ohlcv_1d.csv"


def main(days: int = 730, seed: int = 7) -> None:
    rng = random.Random(seed)
    price, t = 100.0, datetime(2022, 1, 1)
    OUT.parent.mkdir(exist_ok=True)
    with open(OUT, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["time", "open", "high", "low", "close", "volume"])
        for i in range(days):
            drift = 0.0004 + 0.002 * math.sin(i / 60)  # slow regime changes
            ret = rng.gauss(drift, 0.022)
            open_ = price
            close = max(1.0, open_ * (1 + ret))
            high = max(open_, close) * (1 + abs(rng.gauss(0, 0.008)))
            low = min(open_, close) * (1 - abs(rng.gauss(0, 0.008)))
            vol = rng.uniform(800, 2500)
            w.writerow(
                [
                    t.date().isoformat(),
                    f"{open_:.2f}",
                    f"{high:.2f}",
                    f"{low:.2f}",
                    f"{close:.2f}",
                    f"{vol:.1f}",
                ]
            )
            price, t = close, t + timedelta(days=1)


if __name__ == "__main__":
    main()
