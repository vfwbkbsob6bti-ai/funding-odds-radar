"""Command-line interface.

Examples:
    funding-odds-radar BTCUSDT
    funding-odds-radar BTCUSDT --format markdown
    funding-odds-radar --screen --limit 10
    funding-odds-radar --screen --max-change 12 --format markdown
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Optional, Sequence

from .client import BinancePublicClient
from .render import detail_to_markdown, screen_to_markdown


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="funding-odds-radar",
        description=(
            "Funding-rate positioning, support/resistance geometry and a "
            "transparent setup score for Binance USDT pairs, from public "
            "data only (no API key). Not financial advice."
        ),
    )
    parser.add_argument(
        "symbol",
        nargs="?",
        help="USDT pair to inspect, e.g. BTCUSDT (omit with --screen)",
    )
    parser.add_argument(
        "--screen",
        action="store_true",
        help="screen the market for liquid, high-amplitude USDT pairs",
    )
    parser.add_argument(
        "--format",
        choices=("json", "markdown"),
        default="json",
        help="output format (default: json)",
    )
    parser.add_argument("--limit", type=int, default=25, help="screen row limit")
    parser.add_argument(
        "--min-volume",
        type=float,
        default=30_000_000,
        help="screen: minimum 24h quote volume in USD (default: 30000000)",
    )
    parser.add_argument(
        "--min-amplitude",
        type=float,
        default=6.0,
        help="screen: minimum 24h amplitude in percent (default: 6)",
    )
    parser.add_argument(
        "--max-change",
        type=float,
        default=None,
        help="screen: only pairs with 24h change below this percent",
    )
    parser.add_argument(
        "--min-change",
        type=float,
        default=None,
        help="screen: only pairs with 24h change above this percent",
    )
    return parser


def main(argv: Optional[Sequence[str]] = None, client=None) -> int:
    args = build_parser().parse_args(argv)
    client = client or BinancePublicClient()

    if args.screen:
        rows = client.screen(
            limit=args.limit,
            min_quote_volume_usd=args.min_volume,
            min_amplitude_pct=args.min_amplitude,
            max_change_pct=args.max_change,
            min_change_pct=args.min_change,
        )
        if args.format == "markdown":
            sys.stdout.write(screen_to_markdown(rows))
        else:
            print(json.dumps(rows, ensure_ascii=False, indent=2))
        return 0

    if not args.symbol:
        build_parser().print_usage(sys.stderr)
        print("error: provide a symbol (e.g. BTCUSDT) or use --screen", file=sys.stderr)
        return 2

    detail = client.symbol_detail(args.symbol)
    if args.format == "markdown":
        sys.stdout.write(detail_to_markdown(detail))
    else:
        print(json.dumps(detail, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
