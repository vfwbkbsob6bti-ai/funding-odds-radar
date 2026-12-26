# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [0.1.0] - 2026-12-26

### Added

- Funding-rate classification in five bands relative to the Binance
  USD-M +0.0100%/8h baseline (neutral / below baseline / shorts paying /
  shorts crowded / longs overheated).
- Support/resistance from clustered 1h swing highs/lows, with next
  support (60h → 200h fallback) and an equal-move breakdown projection.
- Reward/risk geometry for long and short framing.
- Open interest and 24h OI change; EMA20/EMA60 (1h).
- Transparent 0–100 setup score with full component breakdown.
- Market screen for liquid, high-amplitude USDT pairs (stablecoins and
  leveraged tokens excluded), with opt-in 24h-change filters.
- CLI with JSON (default) and Markdown output; `python -m
  funding_odds_radar` supported.
- Fully offline pytest suite (pure functions + injected fake fetch).
- English and Simplified Chinese READMEs.

[Unreleased]: https://github.com/vfwbkbsob6bti-ai/funding-odds-radar/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/vfwbkbsob6bti-ai/funding-odds-radar/releases/tag/v0.1.0
