"""Core, dependency-free analytics for funding-odds-radar.

Everything in this module is a pure function: no network access, no
credentials, no side effects.  The heuristics here were distilled from a
personal market-screening workflow and are intentionally transparent --
every score ships with its component breakdown so users can audit (and
disagree with) the reasoning.

Nothing here is financial advice.  Scores describe *positioning and
geometry* (where price sits between support and resistance, how crowded
funding is), never a prediction of future price.
"""

from __future__ import annotations

import math
from typing import Iterable, Optional, Sequence

# Binance USD-M perpetuals settle funding every 8 hours.  The market's
# default ("neutral") rate is +0.0100% per interval, so readings are
# classified relative to that baseline rather than relative to zero.
FUNDING_BASELINE_PCT = 0.01

STABLECOINS = {
    "USDC", "FDUSD", "TUSD", "USD1", "RLUSD", "BUSD", "DAI", "USDP",
    "EUR", "GBP", "BRL", "TRY", "UAH", "ARS", "MXN", "NGN", "ZAR",
    "VAI", "XUSD", "USDJ", "EURI", "AEUR", "XEUR",
}
LEVERAGED_SUFFIXES = ("UP", "DOWN", "BULL", "BEAR")


def base_of(symbol: str) -> str:
    """Return the base asset of a USDT-quoted symbol (``BTCUSDT`` -> ``BTC``)."""
    symbol = symbol.upper()
    return symbol[:-4] if symbol.endswith("USDT") else symbol


def is_excluded(symbol: str) -> bool:
    """True for stablecoin pairs and leveraged-token pairs.

    Those instruments do not behave like ordinary spot markets (pegged
    prices, daily leverage resets), so screening them for support /
    resistance setups produces noise.
    """
    base = base_of(symbol)
    if base in STABLECOINS:
        return True
    return any(
        base.endswith(suffix) and len(base) > len(suffix) + 1
        for suffix in LEVERAGED_SUFFIXES
    )


def classify_funding(rate_pct: Optional[float]) -> dict:
    """Classify an 8h funding rate (in percent) against the +0.0100% baseline.

    ``rate_pct`` is a percentage value: ``0.0097`` means +0.0097% per
    8-hour interval.  Bands:

    ============================  ======================
    rate (% / 8h)                 key
    ============================  ======================
    ``> +0.0300``                 ``long_overheated``
    ``+0.0050 .. +0.0300``        ``neutral``
    ``0 .. +0.0050``              ``below_baseline``
    ``-0.0200 .. 0``              ``short_paying``
    ``<= -0.0200``                ``short_crowded``
    ============================  ======================
    """
    if rate_pct is None or (isinstance(rate_pct, float) and math.isnan(rate_pct)):
        return {
            "key": "unknown",
            "label": "Unknown",
            "description": "Funding data unavailable; no positioning read.",
            "baseline_pct": FUNDING_BASELINE_PCT,
        }
    if rate_pct > 0.03:
        key, label, desc = (
            "long_overheated",
            "Longs overheated",
            "Longs pay a large premium over baseline; chasing longs here "
            "means paying crowded positioning.",
        )
    elif rate_pct >= 0.005:
        key, label, desc = (
            "neutral",
            "Neutral",
            "Near the +0.0100% baseline; neither side is paying a "
            "crowding premium.",
        )
    elif rate_pct >= 0:
        key, label, desc = (
            "below_baseline",
            "Below baseline",
            "Below the +0.0100% baseline but still positive; positioning "
            "leans slightly defensive without shorts paying yet.",
        )
    elif rate_pct > -0.02:
        key, label, desc = (
            "short_paying",
            "Shorts paying",
            "Negative funding: shorts pay longs. Fresh shorts are "
            "subsidising the other side.",
        )
    else:
        key, label, desc = (
            "short_crowded",
            "Shorts crowded",
            "Deeply negative funding; short crowding raises squeeze risk.",
        )
    return {
        "key": key,
        "label": label,
        "description": desc,
        "baseline_pct": FUNDING_BASELINE_PCT,
    }


def ema(values: Sequence[float], period: int) -> list[float]:
    """Exponential moving average series (seeded with the first value)."""
    if period <= 0:
        raise ValueError("period must be positive")
    if not values:
        return []
    k = 2 / (period + 1)
    out = [float(values[0])]
    for value in values[1:]:
        out.append(float(value) * k + out[-1] * (1 - k))
    return out


def cluster_levels(
    prices: Iterable[float], tol_pct: float = 0.006
) -> list[tuple[float, int]]:
    """Cluster nearby prices; return ``[(cluster_mean, touches), ...]``.

    Clusters are sorted by touch count, descending.  Two prices belong to
    the same cluster when they are within ``tol_pct`` (default 0.6%) of the
    running cluster mean.
    """
    clusters: list[list] = []  # [mean, [prices]]
    for price in sorted(float(p) for p in prices):
        if price <= 0:
            continue
        for cluster in clusters:
            if abs(price - cluster[0]) / cluster[0] <= tol_pct:
                cluster[1].append(price)
                cluster[0] = sum(cluster[1]) / len(cluster[1])
                break
        else:
            clusters.append([price, [price]])
    return sorted(
        ((mean, len(members)) for mean, members in clusters),
        key=lambda item: -item[1],
    )


def _swing_points(klines: Sequence[Sequence]) -> tuple[list[float], list[float]]:
    """Local swing highs/lows from Binance-style kline rows.

    Kline layout: ``[open_time, open, high, low, close, volume, ...]``.
    """
    highs: list[float] = []
    lows: list[float] = []
    for i in range(1, len(klines) - 1):
        high, low = float(klines[i][2]), float(klines[i][3])
        prev_high, prev_low = float(klines[i - 1][2]), float(klines[i - 1][3])
        next_high, next_low = float(klines[i + 1][2]), float(klines[i + 1][3])
        if high >= prev_high and high >= next_high:
            highs.append(high)
        if low <= prev_low and low <= next_low:
            lows.append(low)
    return highs, lows


def deeper_support(klines_long: Sequence[Sequence], support: float) -> float:
    """Nearest swing-low cluster below ``support`` in a longer window."""
    _, lows = _swing_points(klines_long)
    below = [c for c in cluster_levels(lows) if c[0] < support * 0.999]
    if below:
        return max(below, key=lambda c: c[0])[0]
    all_lows = [float(k[3]) for k in klines_long if float(k[3]) < support * 0.999]
    return max(all_lows) if all_lows else support


def support_resistance(
    klines: Sequence[Sequence], price: float, window: int = 24
) -> dict:
    """Nearest support / resistance from clustered swing points.

    Uses the last ``window`` hourly candles for swing detection and falls
    back to the 60-candle extremes when no cluster sits on the correct
    side of price.  ``support_next`` is the next cluster below support
    (or the window low); callers may refine it with :func:`deeper_support`
    over a longer window.
    """
    if not klines:
        raise ValueError("klines must not be empty")
    recent = klines[-window:]
    swing_highs, swing_lows = _swing_points(recent)
    resistance_clusters = [
        c for c in cluster_levels(swing_highs) if c[0] > price * 1.001
    ]
    support_clusters = [
        c for c in cluster_levels(swing_lows) if c[0] < price * 0.999
    ]
    tail = klines[-60:]
    resistance = (
        min(resistance_clusters, key=lambda c: c[0])[0]
        if resistance_clusters
        else max(float(k[2]) for k in tail)
    )
    support = (
        max(support_clusters, key=lambda c: c[0])[0]
        if support_clusters
        else min(float(k[3]) for k in tail)
    )
    lower = [c for c in cluster_levels(swing_lows) if c[0] < support * 0.999]
    support_next = (
        max(lower, key=lambda c: c[0])[0]
        if lower
        else min(float(k[3]) for k in tail)
    )
    if support_next >= support:
        support_next = min(float(k[3]) for k in tail)
    return {
        "support": support,
        "resistance": resistance,
        "support_next": support_next,
        # Equal-move projection if support breaks: range height shifted down.
        "breakdown_target": support - (resistance - support),
    }


def reward_risk(price: float, support: float, resistance: float) -> dict:
    """Geometric reward/risk for a long at ``price`` and a short at ``price``.

    Long: reward to resistance over risk to support.  Short is the mirror.
    Returns ``None`` ratios when the geometry is degenerate.
    """
    long_risk = price - support
    long_reward = resistance - price
    return {
        "long": (long_reward / long_risk) if long_risk > 0 and long_reward > 0 else None,
        "short": (long_risk / long_reward) if long_risk > 0 and long_reward > 0 else None,
        "distance_to_support_pct": (long_risk / price * 100) if price > 0 else None,
        "distance_to_resistance_pct": (
            long_reward / price * 100 if price > 0 else None
        ),
    }


_FUNDING_SCORE = {
    "neutral": 15.0,
    "below_baseline": 12.0,
    "short_paying": 10.0,
    "long_overheated": 0.0,
    "short_crowded": 4.0,
    "unknown": 7.5,
}


def score_setup(
    *,
    price: float,
    support: float,
    resistance: float,
    funding_key: str = "unknown",
    oi_change_24h_pct: Optional[float] = None,
    ema20: Optional[float] = None,
    ema60: Optional[float] = None,
) -> dict:
    """Transparent 0-100 heuristic score for a *long-at-support* context.

    Components (max points): location within the support-resistance range
    (30), reward/risk geometry (30), funding crowding (15), open-interest
    change (15), EMA20/60 trend alignment (10).  The breakdown is returned
    alongside the total so the number is never a black box.

    A high score means "price is near support, geometry is favourable and
    positioning is not crowded against you" -- it is not a forecast.
    """
    breakdown: dict[str, float] = {}

    span = resistance - support
    if span > 0 and price > 0:
        position = (price - support) / span  # 0 at support, 1 at resistance
        breakdown["location"] = round(30 * max(0.0, min(1.0, 1 - position)), 2)
    else:
        breakdown["location"] = 0.0

    rr = reward_risk(price, support, resistance)["long"]
    breakdown["reward_risk"] = round(30 * min(rr, 3.0) / 3.0, 2) if rr else 0.0

    breakdown["funding"] = _FUNDING_SCORE.get(funding_key, 7.5)

    if oi_change_24h_pct is None:
        breakdown["open_interest"] = 7.5
    elif 0 <= oi_change_24h_pct <= 15:
        breakdown["open_interest"] = 15.0  # fresh participation, not euphoric
    elif -10 <= oi_change_24h_pct < 0:
        breakdown["open_interest"] = 9.0  # mild deleveraging
    elif oi_change_24h_pct > 15:
        breakdown["open_interest"] = 5.0  # leverage piling in fast
    else:
        breakdown["open_interest"] = 3.0  # heavy unwinding

    if ema20 is None or ema60 is None:
        breakdown["trend"] = 5.0
    elif ema20 > ema60 and price >= ema20:
        breakdown["trend"] = 10.0
    elif ema20 > ema60:
        breakdown["trend"] = 7.0
    elif price >= ema20:
        breakdown["trend"] = 4.0
    else:
        breakdown["trend"] = 1.0

    total = round(sum(breakdown.values()), 2)
    if total >= 70:
        grade = "favourable_geometry"
    elif total >= 50:
        grade = "mixed"
    elif total >= 30:
        grade = "unfavourable_geometry"
    else:
        grade = "poor_geometry"
    return {"score": total, "grade": grade, "breakdown": breakdown}
