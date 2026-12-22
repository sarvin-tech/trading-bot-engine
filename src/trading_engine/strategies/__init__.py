from .base import Strategy
from .rsi_reversion import RsiMeanReversion
from .sma_cross import SmaCrossover

REGISTRY = {
    SmaCrossover.name: SmaCrossover,
    RsiMeanReversion.name: RsiMeanReversion,
}

__all__ = ["REGISTRY", "RsiMeanReversion", "SmaCrossover", "Strategy"]
