from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence

from ..models import Bar, Signal


class Strategy(ABC):
    """A strategy looks at the bars seen so far and returns one signal.

    It must only use `history` (bars up to and including the current one), so a
    backtest can never peek at the future.
    """

    name: str = "strategy"

    @abstractmethod
    def on_bar(self, history: Sequence[Bar], in_position: bool) -> Signal: ...

    def warmup(self) -> int:
        """Bars needed before the strategy can produce a non-HOLD signal."""
        return 0
