"""Offline tests for the public-data client, using a fake fetch function."""

from funding_odds_radar.client import BinancePublicClient


def _klines(n=60, base=100.0):
    rows = []
    for i in range(n):
        swing = 10 if i % 2 == 0 else -10
        high = base + 10 + (5 if swing > 0 else 0)
        low = base - 10 - (5 if swing < 0 else 0)
        if i % 10 == 5:
            low = base - 22  # occasional deeper swing low = next support
        rows.append([i, str(base), str(high), str(low), str(base), "1"])
    return rows


def make_client(fail_futures=False):
    def fetch(url):
        if "ticker/24hr?symbol=" in url:
            return {
                "lastPrice": "100", "priceChangePercent": "2.5",
                "quoteVolume": "500000000", "highPrice": "112", "lowPrice": "92",
            }
        if "klines" in url:
            return _klines(200 if "limit=200" in url else 60)
        if fail_futures:
            raise RuntimeError("futures endpoint down")
        if "premiumIndex" in url:
            return {"lastFundingRate": "0.0001"}  # +0.0100% = baseline
        if "openInterestHist" in url:
            return [
                {"sumOpenInterest": "1000"},
                {"sumOpenInterest": "1100"},
            ]
        if "openInterest" in url:
            return {"openInterest": "1100"}
        raise AssertionError(f"unexpected url {url}")

    return BinancePublicClient(fetch=fetch)


def test_symbol_detail_happy_path():
    detail = make_client().symbol_detail("btcusdt")
    assert detail["symbol"] == "BTCUSDT"
    assert detail["price"] == 100.0
    assert detail["funding_rate_pct"] == 0.01
    assert detail["funding"]["key"] == "neutral"
    assert detail["open_interest"] == 1100.0
    assert detail["oi_change_24h_pct"] == 10.0
    assert detail["support"] < detail["price"] < detail["resistance"]
    assert 0 <= detail["setup"]["score"] <= 100
    assert detail["notes"] == []


def test_symbol_detail_degrades_without_futures_data():
    detail = make_client(fail_futures=True).symbol_detail("BTCUSDT")
    assert detail["funding_rate"] is None
    assert detail["funding"]["key"] == "unknown"
    assert detail["open_interest"] is None
    assert detail["oi_change_24h_pct"] is None
    assert len(detail["notes"]) == 3  # funding, OI, OI history
    assert detail["price"] == 100.0  # spot side still works


def test_screen_filters_and_sorts():
    tickers = [
        # liquid + wide range: kept
        {"symbol": "BTCUSDT", "lastPrice": "100", "priceChangePercent": "3",
         "quoteVolume": "900000000", "highPrice": "110", "lowPrice": "95"},
        # liquid + wide range but smaller volume: kept, second
        {"symbol": "ETHUSDT", "lastPrice": "10", "priceChangePercent": "15",
         "quoteVolume": "100000000", "highPrice": "11", "lowPrice": "9.5"},
        # too quiet: dropped
        {"symbol": "SOLUSDT", "lastPrice": "10", "priceChangePercent": "1",
         "quoteVolume": "100000000", "highPrice": "10.2", "lowPrice": "9.9"},
        # stablecoin pair: dropped
        {"symbol": "USDCUSDT", "lastPrice": "1", "priceChangePercent": "8",
         "quoteVolume": "100000000", "highPrice": "1.1", "lowPrice": "0.95"},
        # non-USDT quote: dropped
        {"symbol": "ETHBTC", "lastPrice": "0.03", "priceChangePercent": "9",
         "quoteVolume": "100000000", "highPrice": "0.033", "lowPrice": "0.029"},
    ]
    client = BinancePublicClient(fetch=lambda url: tickers)
    rows = client.screen()
    assert [r["symbol"] for r in rows] == ["BTCUSDT", "ETHUSDT"]
    # opt-in change cap excludes the +15% mover
    rows = client.screen(max_change_pct=12)
    assert [r["symbol"] for r in rows] == ["BTCUSDT"]
    assert client.screen(limit=1)[0]["symbol"] == "BTCUSDT"
