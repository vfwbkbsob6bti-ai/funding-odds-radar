"""Offline CLI tests with a stub client."""

import json

from funding_odds_radar.cli import main


class StubClient:
    def symbol_detail(self, symbol):
        return {
            "symbol": symbol.upper(),
            "price": 100.0,
            "change_pct_24h": 2.5,
            "amplitude_pct": 8.0,
            "quote_volume_usd": 500_000_000.0,
            "ema20_1h": 99.0,
            "ema60_1h": 97.0,
            "support": 90.0,
            "support_next": 85.0,
            "resistance": 110.0,
            "reward_risk": {
                "long": 1.0, "short": 1.0,
                "distance_to_support_pct": 10.0,
                "distance_to_resistance_pct": 10.0,
            },
            "funding_rate_pct": 0.01,
            "funding": {
                "key": "neutral", "label": "Neutral",
                "description": "Near baseline.",
            },
            "open_interest": 1100.0,
            "oi_change_24h_pct": 10.0,
            "setup": {"score": 62.5, "grade": "mixed", "breakdown": {"location": 15}},
            "notes": [],
        }

    def screen(self, **kwargs):
        return [
            {
                "symbol": "BTCUSDT", "base": "BTC", "price": 100.0,
                "change_pct_24h": 3.0, "quote_volume_usd": 900_000_000.0,
                "amplitude_pct": 15.8,
            }
        ]


def test_cli_detail_json(capsys):
    assert main(["BTCUSDT"], client=StubClient()) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["symbol"] == "BTCUSDT"
    assert payload["funding"]["key"] == "neutral"


def test_cli_detail_markdown(capsys):
    assert main(["BTCUSDT", "--format", "markdown"], client=StubClient()) == 0
    out = capsys.readouterr().out
    assert "## BTCUSDT" in out
    assert "Not financial advice" in out


def test_cli_screen_json_and_markdown(capsys):
    assert main(["--screen", "--limit", "5"], client=StubClient()) == 0
    rows = json.loads(capsys.readouterr().out)
    assert rows[0]["symbol"] == "BTCUSDT"

    assert main(["--screen", "--format", "markdown"], client=StubClient()) == 0
    assert "| BTCUSDT |" in capsys.readouterr().out


def test_cli_requires_symbol_or_screen(capsys):
    assert main([], client=StubClient()) == 2
    assert "provide a symbol" in capsys.readouterr().err
