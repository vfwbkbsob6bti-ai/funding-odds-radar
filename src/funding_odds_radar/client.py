"""Read-only client for Binance *public* market-data endpoints.

No API key is required or accepted: every endpoint used here is public.
Missing futures data (funding / open interest) degrades to ``None`` plus a
human-readable entry in ``notes`` -- values are never fabricated.
"""

from __future__ import annotations

import json
import urllib.request
from typing import Callable, Optional

from .core import (
    base_of,
    classify_funding,
    deeper_support,
    ema,
    is_excluded,
    reward_risk,
    score_setup,
    support_resistance,
)

SPOT_BASE = "https://data-api.binance.vision"
FUTURES_BASE = "https://www.binance.com"
_HEADERS = {
    "User-Agent": "funding-odds-radar/0.1 (+https://github.com/)",
    "Accept": "application/json",
}

Fetch = Callable[[str], object]


def _default_fetch(url: str, timeout: float = 20.0):
    request = urllib.request.Request(url, headers=_HEADERS)
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


class BinancePublicClient:
    """Thin wrapper over the public spot + USD-M futures endpoints."""

    def __init__(
        self,
        fetch: Optional[Fetch] = None,
        spot_base: str = SPOT_BASE,
        futures_base: str = FUTURES_BASE,
    ) -> None:
        self._fetch = fetch or _default_fetch
        self.spot_base = spot_base.rstrip("/")
        self.futures_base = futures_base.rstrip("/")

    # -- single symbol ----------------------------------------------------
    def symbol_detail(self, symbol: str) -> dict:
        symbol = symbol.upper()
        notes: list[str] = []

        ticker = self._fetch(f"{self.spot_base}/api/v3/ticker/24hr?symbol={symbol}")
        price = float(ticker["lastPrice"])
        klines = self._fetch(
            f"{self.spot_base}/api/v3/klines?symbol={symbol}&interval=1h&limit=60"
        )
        closes = [float(k[4]) for k in klines]
        ema20 = ema(closes, 20)[-1]
        ema60 = ema(closes, 60)[-1]

        levels = support_resistance(klines, price)
        support, resistance = levels["support"], levels["resistance"]
        support_next = levels["support_next"]
        if support_next >= support * 0.999:
            # No lower cluster in 60h: look at a 200h window before giving up.
            try:
                klines_long = self._fetch(
                    f"{self.spot_base}/api/v3/klines"
                    f"?symbol={symbol}&interval=1h&limit=200"
                )
                support_next = deeper_support(klines_long, support)
            except Exception as exc:  # noqa: BLE001 - degrade, don't crash
                notes.append(f"support_next extended-window lookup failed: {exc}")
        if support_next >= support * 0.999:
            support_next = levels["breakdown_target"]
            notes.append(
                "support_next: no real swing low below support in 200h; "
                "using equal-move projection instead"
            )

        funding_rate = None
        try:
            premium = self._fetch(
                f"{self.futures_base}/fapi/v1/premiumIndex?symbol={symbol}"
            )
            funding_rate = float(premium["lastFundingRate"])
        except Exception as exc:  # noqa: BLE001
            notes.append(f"funding_rate unavailable: {exc}")

        open_interest = None
        try:
            oi = self._fetch(
                f"{self.futures_base}/fapi/v1/openInterest?symbol={symbol}"
            )
            open_interest = float(oi["openInterest"])
        except Exception as exc:  # noqa: BLE001
            notes.append(f"open_interest unavailable: {exc}")

        oi_change_24h_pct = None
        try:
            history = self._fetch(
                f"{self.futures_base}/futures/data/openInterestHist"
                f"?symbol={symbol}&period=1h&limit=25"
            )
            if len(history) >= 2:
                then = float(history[0]["sumOpenInterest"])
                latest = float(history[-1]["sumOpenInterest"])
                if then > 0:
                    oi_change_24h_pct = (latest - then) / then * 100
                    if open_interest is None:
                        open_interest = latest
        except Exception as exc:  # noqa: BLE001
            notes.append(f"oi_change_24h_pct unavailable: {exc}")

        funding_pct = funding_rate * 100 if funding_rate is not None else None
        funding = classify_funding(funding_pct)
        high_24h, low_24h = float(ticker["highPrice"]), float(ticker["lowPrice"])

        return {
            "symbol": symbol,
            "base": base_of(symbol),
            "price": price,
            "change_pct_24h": float(ticker["priceChangePercent"]),
            "quote_volume_usd": float(ticker["quoteVolume"]),
            "high_24h": high_24h,
            "low_24h": low_24h,
            "amplitude_pct": (high_24h - low_24h) / low_24h * 100 if low_24h else None,
            "ema20_1h": ema20,
            "ema60_1h": ema60,
            "support": support,
            "resistance": resistance,
            "support_next": support_next,
            "breakdown_target": levels["breakdown_target"],
            "reward_risk": reward_risk(price, support, resistance),
            "funding_rate": funding_rate,
            "funding_rate_pct": funding_pct,
            "funding": funding,
            "open_interest": open_interest,
            "oi_change_24h_pct": oi_change_24h_pct,
            "setup": score_setup(
                price=price,
                support=support,
                resistance=resistance,
                funding_key=funding["key"],
                oi_change_24h_pct=oi_change_24h_pct,
                ema20=ema20,
                ema60=ema60,
            ),
            "notes": notes,
            "sources": {
                "ticker_klines": "data-api.binance.vision /api/v3 (24hr ticker, 1h klines)",
                "funding": "www.binance.com/fapi/v1/premiumIndex",
                "open_interest": "www.binance.com/fapi/v1/openInterest",
                "oi_history": "www.binance.com/futures/data/openInterestHist (1h x25)",
            },
        }

    # -- market screen ------------------------------------------------------
    def screen(
        self,
        limit: int = 25,
        min_quote_volume_usd: float = 30_000_000,
        min_amplitude_pct: float = 6.0,
        max_change_pct: Optional[float] = None,
        min_change_pct: Optional[float] = None,
    ) -> list[dict]:
        """Liquid, high-amplitude USDT pairs sorted by 24h quote volume.

        Defaults look for markets that actually moved (amplitude > 6%) with
        enough liquidity to matter (>= $30M quote volume).  Change filters
        are opt-in.
        """
        tickers = self._fetch(f"{self.spot_base}/api/v3/ticker/24hr")
        candidates = []
        for ticker in tickers:
            symbol = ticker["symbol"]
            if not symbol.endswith("USDT") or is_excluded(symbol):
                continue
            quote_volume = float(ticker["quoteVolume"])
            high, low = float(ticker["highPrice"]), float(ticker["lowPrice"])
            if low <= 0:
                continue
            amplitude = (high - low) / low * 100
            change = float(ticker["priceChangePercent"])
            if quote_volume < min_quote_volume_usd or amplitude <= min_amplitude_pct:
                continue
            if max_change_pct is not None and change >= max_change_pct:
                continue
            if min_change_pct is not None and change <= min_change_pct:
                continue
            candidates.append(
                {
                    "symbol": symbol,
                    "base": base_of(symbol),
                    "price": float(ticker["lastPrice"]),
                    "change_pct_24h": change,
                    "quote_volume_usd": quote_volume,
                    "amplitude_pct": amplitude,
                }
            )
        candidates.sort(key=lambda c: -c["quote_volume_usd"])
        return candidates[:limit]
