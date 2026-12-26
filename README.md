# funding-odds-radar

[![CI](https://github.com/vfwbkbsob6bti-ai/funding-odds-radar/actions/workflows/ci.yml/badge.svg)](https://github.com/vfwbkbsob6bti-ai/funding-odds-radar/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**Funding-rate positioning + support/resistance odds geometry for Binance
USDT pairs — public data only, no API key, zero dependencies.**

[中文说明](README.zh-CN.md)

Most funding-rate tools print a raw number like `+0.0097%` and leave the
interpretation to you. But Binance USD-M perpetuals settle every 8 hours
with a *default* rate of **+0.0100%** — so `+0.0097%` is not "longs are
paying, bearish!", it is almost exactly neutral. Reading funding against
zero instead of against its baseline is one of the most common mistakes in
crypto market commentary.

`funding-odds-radar` encodes that baseline, and combines it with:

- **Funding classification** — five bands relative to the +0.0100%/8h
  baseline (neutral / below baseline / shorts paying / shorts crowded /
  longs overheated).
- **Support & resistance** — clustered swing highs/lows from 1h candles
  (touches within 0.6% merge into one level), plus next support and an
  equal-move breakdown projection.
- **Reward/risk geometry** — distance to support vs. resistance, as ratios
  for both long-at-support and short-at-resistance framing.
- **Open interest** — current OI and 24h change.
- **EMA20 / EMA60 (1h)** trend context.
- **A transparent setup score (0–100)** — location, reward/risk, funding
  crowding, OI change and trend, always shipped with its full component
  breakdown. No black box.
- **Market screen** — liquid (≥ $30M 24h quote volume), high-amplitude
  (> 6%) USDT pairs, stablecoins and leveraged tokens excluded.

Everything is read-only against Binance **public** endpoints. There is no
API-key support, no account access, and no order placement — by design.

## Install

Requires Python 3.10+. From a checkout:

```bash
git clone https://github.com/vfwbkbsob6bti-ai/funding-odds-radar.git
cd funding-odds-radar
pip install .
```

Or run without installing:

```bash
PYTHONPATH=src python -m funding_odds_radar BTCUSDT
```

## Usage

```bash
# Single symbol, JSON (default)
funding-odds-radar BTCUSDT

# Single symbol, human-readable Markdown
funding-odds-radar BTCUSDT --format markdown

# Screen the market
funding-odds-radar --screen --limit 10
funding-odds-radar --screen --min-volume 50000000 --min-amplitude 8
funding-odds-radar --screen --max-change 12 --format markdown
```

### Example output (Markdown)

Captured from a live run; numbers change with the market. Full JSON and
screen examples live in [`examples/`](examples/).

```markdown
## BTCUSDT — funding & odds snapshot

- Price: **49,414.99** (24h +0.01%, amplitude 3.31%, quote volume $788,390,758)
- EMA20 (1h): 49,356.435207 · EMA60 (1h): 49,066.687331
- Support: **49,248.863333** (-0.34% away) · next support 48,782.253333
- Resistance: **50,221.225** (+1.63% away)
- Reward/risk (long geometry): 4.85 : 1 · (short geometry): 0.21 : 1
- Funding (8h): **+0.0023%** — Below baseline. Below the +0.0100% baseline
  but still positive; positioning leans slightly defensive without shorts
  paying yet.
- Open interest: 117,019.17 (24h change +0.33%)
- Setup score: **91.87/100** (favourable_geometry) — location 24.87,
  reward_risk 30.0, funding 12.0, open_interest 15.0, trend 10.0
```

### Library use

```python
from funding_odds_radar import BinancePublicClient, classify_funding

print(classify_funding(0.0097)["key"])   # "neutral" — not "longs paying"!

detail = BinancePublicClient().symbol_detail("ETHUSDT")
print(detail["funding"], detail["setup"])
```

## Methodology

### Funding bands (per 8h interval)

| Rate | Key | Reading |
| --- | --- | --- |
| `> +0.0300%` | `long_overheated` | Longs pay a large crowding premium |
| `+0.0050% … +0.0300%` | `neutral` | Around the +0.0100% baseline |
| `0 … +0.0050%` | `below_baseline` | Defensive lean, shorts not paying yet |
| `-0.0200% … 0` | `short_paying` | Shorts subsidise longs |
| `≤ -0.0200%` | `short_crowded` | Short crowding; squeeze risk |

### Support / resistance

Swing highs/lows are detected on the last 24 hourly candles; levels within
0.6% of each other are clustered (touch count = cluster weight). The
nearest cluster below price is support, the nearest above is resistance.
If no lower cluster exists in 60h, a 200h window is searched; failing
that, an equal-move projection is used and **explicitly flagged** in
`notes`. Missing futures data degrades to `null` + a note — values are
never fabricated.

### Setup score

A heuristic for a *long-at-support* context, max 100 points: location
within the range (30), reward/risk capped at 3:1 (30), funding crowding
(15), 24h OI change (15), EMA20/60 alignment (10). It describes
positioning and geometry, **not** expected returns. Treat it as a
checklist that forces you to look at all five inputs, and read the
breakdown before the total.

### Data sources (all public, no key)

| Data | Endpoint |
| --- | --- |
| 24h ticker, 1h klines | `data-api.binance.vision/api/v3` |
| Funding rate | `www.binance.com/fapi/v1/premiumIndex` |
| Open interest | `www.binance.com/fapi/v1/openInterest` |
| OI history (24h change) | `www.binance.com/futures/data/openInterestHist` |

Note: Binance restricts some endpoints by region; if futures data is
unavailable from your network, the tool still returns the spot-side
analysis with funding/OI marked unavailable.

## Development

```bash
pip install -e ".[dev]"
python -m pytest -q        # fully offline: pure functions + fake fetch
```

## Disclaimer

This tool is for information and research only. It is **not financial
advice**, not a trading signal, and not a recommendation to buy, sell or
hold any asset. Cryptocurrency derivatives are high-risk; funding rates
and support levels describe the recent past, not the future. Do your own
research.

## License

[MIT](LICENSE)
