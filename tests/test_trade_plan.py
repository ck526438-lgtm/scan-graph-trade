from helpers import make_candles

from scan_graph_trade.analysis import (
    assess_structure,
    build_trade_plan,
    compute_indicators,
    detect_chart_patterns,
    find_levels,
    find_trendlines,
)
from scan_graph_trade.patterns import detect_patterns


def _analyze(closes):
    candles = make_candles(closes)
    indicators = compute_indicators(candles)
    atr_value = indicators.atr14 if indicators else None
    trend = assess_structure(candles, atr_value)
    levels = find_levels(candles, trend.swings, atr_value)
    lines = find_trendlines(candles, trend.swings, atr_value)
    chart_patterns = detect_chart_patterns(candles, trend.swings, lines, atr_value)
    plan = build_trade_plan(
        candles, trend, levels, indicators, chart_patterns, detect_patterns(candles), True
    )
    return candles, plan


def test_uptrend_produces_long_plan():
    candles, plan = _analyze([100 + i for i in range(80)])
    assert plan.bias == "long"
    assert plan.score > 0
    assert plan.entry == candles[-1].close
    assert plan.stop is not None and plan.stop < plan.entry
    assert plan.target1 is not None and plan.target1 > plan.entry
    assert plan.risk_reward is not None and plan.risk_reward >= 1
    assert plan.reasons


def test_downtrend_produces_short_plan():
    candles, plan = _analyze([200 - i for i in range(80)])
    assert plan.bias == "short"
    assert plan.score < 0
    assert plan.entry == candles[-1].close
    assert plan.stop is not None and plan.stop > plan.entry
    assert plan.target1 is not None and plan.target1 < plan.entry


def test_short_history_returns_neutral_plan_with_warning():
    _, plan = _analyze([100, 101, 102])
    assert plan.bias == "neutral"
    assert plan.entry is None
    assert any("court" in warning.lower() for warning in plan.warnings)


def test_plan_warns_about_uncalibrated_prices():
    candles = make_candles([100 + i for i in range(80)])
    indicators = compute_indicators(candles)
    trend = assess_structure(candles, indicators.atr14 if indicators else None)
    plan = build_trade_plan(candles, trend, [], indicators, [], [], calibrated=False)
    assert any("non calibré" in warning for warning in plan.warnings)
