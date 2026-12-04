from helpers import make_candles

from scan_graph_trade.analysis.levels import find_levels
from scan_graph_trade.analysis.trendlines import find_trendlines
from scan_graph_trade.models import SwingPoint


def test_levels_cluster_touches_and_kind():
    candles = make_candles([100.0] * 6)
    swings = [
        SwingPoint(0, 110.0, "high"),
        SwingPoint(1, 110.5, "high"),
        SwingPoint(2, 109.6, "high"),
        SwingPoint(3, 90.0, "low"),
        SwingPoint(4, 90.4, "low"),
    ]
    levels = find_levels(candles, swings, atr_value=2.0)
    by_kind = {level.kind: level for level in levels}
    assert by_kind["resistance"].touches == 3
    assert by_kind["support"].touches == 2
    assert 0 < by_kind["resistance"].strength <= 1


def test_levels_require_two_touches():
    candles = make_candles([100.0] * 4)
    swings = [SwingPoint(0, 110.0, "high"), SwingPoint(1, 90.0, "low")]
    assert find_levels(candles, swings, atr_value=2.0) == []


def test_trendlines_fit_rising_pivots():
    candles = make_candles([100.0] * 21)
    swings = [SwingPoint(i * 5, 10 + i * 5, "low") for i in range(4)]
    swings += [SwingPoint(i * 5, 20 + i * 5, "high") for i in range(4)]
    lines = find_trendlines(candles, swings, atr_value=2.0)
    by_kind = {line.kind: line for line in lines}
    assert abs(by_kind["support"].slope - 1.0) < 1e-9
    assert abs(by_kind["resistance"].slope - 1.0) < 1e-9
    assert by_kind["support"].touches >= 3
    assert by_kind["support"].status == "active"
    assert by_kind["resistance"].status == "broken"
