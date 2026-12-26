"""Offline unit tests for the pure analytics core."""

import pytest

from funding_odds_radar.core import (
    base_of,
    classify_funding,
    cluster_levels,
    ema,
    is_excluded,
    reward_risk,
    score_setup,
    support_resistance,
)


@pytest.mark.parametrize(
    "rate_pct,key",
    [
        (None, "unknown"),
        (0.05, "long_overheated"),
        (0.0301, "long_overheated"),
        (0.03, "neutral"),  # boundary: overheated is strictly above 0.03
        (0.01, "neutral"),  # the baseline itself
        (0.005, "neutral"),  # lower boundary of the neutral band
        (0.0049, "below_baseline"),
        (0.0, "below_baseline"),
        (-0.0001, "short_paying"),
        (-0.0199, "short_paying"),
        (-0.02, "short_crowded"),  # boundary: crowded at -0.02 and below
        (-0.08, "short_crowded"),
    ],
)
def test_classify_funding_bands(rate_pct, key):
    result = classify_funding(rate_pct)
    assert result["key"] == key
    assert result["baseline_pct"] == 0.01
    assert result["label"]
    assert result["description"]


def test_ema_constant_series():
    assert ema([10.0] * 5, 20) == [10.0] * 5


def test_ema_tracks_step_up():
    series = ema([100.0] * 10 + [110.0] * 10, 5)
    assert series[0] == 100.0
    assert 100.0 < series[-1] < 110.0
    assert series == sorted(series)  # monotonic after a step up


def test_ema_rejects_bad_period_and_handles_empty():
    with pytest.raises(ValueError):
        ema([1.0], 0)
    assert ema([], 20) == []


def test_cluster_levels_groups_nearby_prices():
    clusters = cluster_levels([100.0, 100.3, 100.5, 110.0, 90.0])
    assert clusters[0][1] == 3  # three touches near 100
    assert clusters[0][0] == pytest.approx(100.267, abs=0.01)
    assert {round(c[0]) for c in clusters} == {100, 110, 90}


def test_cluster_levels_ignores_non_positive():
    assert cluster_levels([0, -5, 100.0]) == [(100.0, 1)]


def _kline(high, low, close=None):
    close = close if close is not None else (high + low) / 2
    return [0, str(close), str(high), str(low), str(close), "1"]


def test_support_resistance_finds_swing_clusters():
    # Oscillating candles: swing lows at 90, swing highs at 110, price mid-range.
    klines = []
    for i in range(30):
        if i % 2 == 0:
            klines.append(_kline(110, 95, 100))
        else:
            klines.append(_kline(105, 90, 100))
    levels = support_resistance(klines, price=100.0)
    assert levels["support"] == pytest.approx(90.0)
    assert levels["resistance"] == pytest.approx(110.0)
    assert levels["breakdown_target"] == pytest.approx(70.0)


def test_support_resistance_requires_klines():
    with pytest.raises(ValueError):
        support_resistance([], price=100.0)


def test_reward_risk_geometry():
    rr = reward_risk(price=95, support=90, resistance=110)
    assert rr["long"] == pytest.approx(3.0)
    assert rr["short"] == pytest.approx(1 / 3)
    assert rr["distance_to_support_pct"] == pytest.approx(5 / 95 * 100)


def test_reward_risk_degenerate():
    rr = reward_risk(price=90, support=90, resistance=110)
    assert rr["long"] is None and rr["short"] is None


def test_score_setup_rewards_support_location_and_neutral_funding():
    near_support = score_setup(
        price=91, support=90, resistance=110,
        funding_key="neutral", oi_change_24h_pct=5, ema20=95, ema60=92,
    )
    near_resistance = score_setup(
        price=109, support=90, resistance=110,
        funding_key="long_overheated", oi_change_24h_pct=40, ema20=95, ema60=92,
    )
    assert near_support["score"] > near_resistance["score"]
    assert 0 <= near_resistance["score"] <= 100
    assert set(near_support["breakdown"]) == {
        "location", "reward_risk", "funding", "open_interest", "trend",
    }
    assert near_support["score"] == pytest.approx(
        sum(near_support["breakdown"].values())
    )


def test_score_setup_handles_missing_inputs():
    result = score_setup(price=100, support=90, resistance=110)
    assert 0 <= result["score"] <= 100
    assert result["grade"] in {
        "favourable_geometry", "mixed", "unfavourable_geometry", "poor_geometry",
    }


def test_symbol_helpers():
    assert base_of("BTCUSDT") == "BTC"
    assert base_of("ethusdt") == "ETH"
    assert is_excluded("USDCUSDT")
    assert is_excluded("BTCUPUSDT")
    assert not is_excluded("BTCUSDT")
    assert not is_excluded("HYPEUSDT")
