"""Markdown rendering for CLI output."""

from __future__ import annotations


def _fmt(value, digits=6):
    if value is None:
        return "n/a"
    if isinstance(value, float):
        text = f"{value:,.{digits}f}".rstrip("0").rstrip(".")
        return text or "0"
    return str(value)


def _pct(value, digits=4):
    return "n/a" if value is None else f"{value:+.{digits}f}%"


def detail_to_markdown(detail: dict) -> str:
    rr = detail["reward_risk"]
    setup = detail["setup"]
    lines = [
        f"## {detail['symbol']} — funding & odds snapshot",
        "",
        f"- Price: **{_fmt(detail['price'])}** "
        f"(24h {_pct(detail['change_pct_24h'], 2)}, "
        f"amplitude {_fmt(detail['amplitude_pct'], 2)}%, "
        f"quote volume ${_fmt(detail['quote_volume_usd'], 0)})",
        f"- EMA20 (1h): {_fmt(detail['ema20_1h'])} · EMA60 (1h): {_fmt(detail['ema60_1h'])}",
        f"- Support: **{_fmt(detail['support'])}** "
        f"({_pct(-(rr['distance_to_support_pct'] or 0), 2)} away) · "
        f"next support {_fmt(detail['support_next'])}",
        f"- Resistance: **{_fmt(detail['resistance'])}** "
        f"({_pct(rr['distance_to_resistance_pct'], 2)} away)",
        f"- Reward/risk (long geometry): "
        f"{_fmt(rr['long'], 2)} : 1 · (short geometry): {_fmt(rr['short'], 2)} : 1",
        f"- Funding (8h): **{_pct(detail['funding_rate_pct'])}** — "
        f"{detail['funding']['label']}. {detail['funding']['description']}",
        f"- Open interest: {_fmt(detail['open_interest'], 2)} "
        f"(24h change {_pct(detail['oi_change_24h_pct'], 2)})",
        f"- Setup score: **{setup['score']}/100** ({setup['grade']}) — "
        + ", ".join(f"{k} {v}" for k, v in setup["breakdown"].items()),
    ]
    if detail["notes"]:
        lines += ["", "Notes:"] + [f"- {note}" for note in detail["notes"]]
    lines += [
        "",
        "_Heuristic positioning/geometry read from public data. "
        "Not financial advice._",
    ]
    return "\n".join(lines) + "\n"


def screen_to_markdown(rows: list[dict]) -> str:
    lines = [
        "## Market screen (liquid, high-amplitude USDT pairs)",
        "",
        "| Symbol | Price | 24h change | Amplitude | Quote volume (USD) |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        lines.append(
            f"| {row['symbol']} | {_fmt(row['price'])} | "
            f"{_pct(row['change_pct_24h'], 2)} | {_fmt(row['amplitude_pct'], 2)}% | "
            f"{_fmt(row['quote_volume_usd'], 0)} |"
        )
    if not rows:
        lines.append("| _(no matches)_ | | | | |")
    lines += ["", "_Public market data only. Not financial advice._"]
    return "\n".join(lines) + "\n"
