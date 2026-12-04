from helpers import flat_candles

from scan_graph_trade.analysis.chart_patterns import detect_chart_patterns
from scan_graph_trade.models import SwingPoint, Trendline


def _pattern_names(patterns):
    return {pattern.name for pattern in patterns}


def test_double_top_confirmed_after_neckline_break():
    values = [105.0] * 30
    values[10] = 110.0
    values[15] = 100.0
    values[20] = 110.0
    values[-1] = 96.0
    highs = [SwingPoint(10, 110.0, "high"), SwingPoint(20, 110.0, "high")]
    patterns = detect_chart_patterns(flat_candles(values), highs, [], atr_value=2.0)
    assert "double_top" in _pattern_names(patterns)
    pattern = next(p for p in patterns if p.name == "double_top")
    assert pattern.status == "confirmed" and pattern.direction == "bearish"
    assert pattern.target is not None and pattern.target < pattern.neckline


def test_double_top_invalidated_when_price_recovers():
    values = [105.0] * 30
    values[10] = 110.0
    values[15] = 100.0
    values[20] = 110.0
    values[-1] = 112.0  # retour au-dessus de la ligne de cou
    highs = [SwingPoint(10, 110.0, "high"), SwingPoint(20, 110.0, "high")]
    patterns = detect_chart_patterns(flat_candles(values), highs, [], atr_value=2.0)
    assert "double_top" not in _pattern_names(patterns)


def test_head_and_shoulders_confirmed():
    values = [105.0] * 30
    values[5] = 110.0
    values[10] = 100.0
    values[15] = 122.0
    values[20] = 101.0
    values[25] = 110.0
    values[-1] = 95.0
    highs = [
        SwingPoint(5, 110.0, "high"),
        SwingPoint(15, 122.0, "high"),
        SwingPoint(25, 110.0, "high"),
    ]
    patterns = detect_chart_patterns(flat_candles(values), highs, [], atr_value=2.0)
    assert "head_and_shoulders" in _pattern_names(patterns)


def test_inverse_head_and_shoulders_confirmed():
    values = [95.0] * 30
    values[5] = 90.0
    values[10] = 100.0
    values[15] = 78.0
    values[20] = 99.0
    values[25] = 90.0
    values[-1] = 110.0
    lows = [
        SwingPoint(5, 90.0, "low"),
        SwingPoint(15, 78.0, "low"),
        SwingPoint(25, 90.0, "low"),
    ]
    patterns = detect_chart_patterns(flat_candles(values), lows, [], atr_value=2.0)
    assert "inverse_head_and_shoulders" in _pattern_names(patterns)


def test_symmetrical_triangle_from_trendlines():
    candles = flat_candles([100.0] * 31)
    support = Trendline(
        kind="support", start_index=0, end_index=20, start_price=90.0, end_price=96.0,
        slope=0.3, touches=3, r2=0.9, current=99.0, status="active",
    )
    resistance = Trendline(
        kind="resistance", start_index=0, end_index=20, start_price=110.0, end_price=104.0,
        slope=-0.3, touches=3, r2=0.9, current=101.0, status="active",
    )
    patterns = detect_chart_patterns(
        candles, [SwingPoint(10, 100.0, "high")], [support, resistance], atr_value=2.0
    )
    assert "symmetrical_triangle" in _pattern_names(patterns)
