"""funding-odds-radar: funding positioning + odds geometry from public data."""

from .client import BinancePublicClient
from .core import (
    FUNDING_BASELINE_PCT,
    classify_funding,
    cluster_levels,
    ema,
    reward_risk,
    score_setup,
    support_resistance,
)

__version__ = "0.1.0"

__all__ = [
    "BinancePublicClient",
    "FUNDING_BASELINE_PCT",
    "classify_funding",
    "cluster_levels",
    "ema",
    "reward_risk",
    "score_setup",
    "support_resistance",
    "__version__",
]
