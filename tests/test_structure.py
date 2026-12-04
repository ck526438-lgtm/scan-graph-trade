from helpers import flat_candles, make_candles

from scan_graph_trade.analysis.structure import assess_structure, find_swings


def test_trend_direction_up_on_rising_series():
    trend = assess_structure(make_candles([100 + i for i in range(80)]), atr_value=1.0)
    assert trend.direction == "up"
    assert trend.strength > 0.3
    assert trend.slope_per_candle > 0


def test_trend_direction_down_on_falling_series():
    trend = assess_structure(make_candles([200 - i for i in range(80)]), atr_value=1.0)
    assert trend.direction == "down"
    assert trend.slope_per_candle < 0


def test_trend_direction_range_on_sideways_series():
    closes = [100 + (i % 6) for i in range(120)]
    trend = assess_structure(make_candles(closes), atr_value=2.0)
    assert trend.direction == "range"


def test_find_swings_detects_alternating_pivots():
    closes = [1, 2, 3, 4, 3, 2, 1, 2, 3, 4, 3, 2, 1, 2, 3]
    swings = find_swings(flat_candles(closes), left=2, right=2)
    highs = [s.index for s in swings if s.kind == "high"]
    lows = [s.index for s in swings if s.kind == "low"]
    assert highs[:2] == [3, 9]
    assert lows[:2] == [6, 12]


def test_break_of_structure_is_reported():
    # pivot bas à 100 puis clôtures sous ce niveau
    closes = [100, 104, 108, 104, 100, 104, 108, 112, 108, 104, 100, 96, 92, 96, 100, 104, 100, 96, 92]
    trend = assess_structure(flat_candles(closes), atr_value=1.5)
    assert any("cassure" in event.lower() for event in trend.events)
