"""Précision pro : divergences, liquidité, Fibonacci, note de lecture."""
import numpy as np
from chart_factory import draw_mt5, zigzag_series

from scan_graph_trade.analysis.indicators import stochastic
from scan_graph_trade.analysis.precision import (
    detect_divergences,
    detect_imbalances,
    detect_sweeps,
    fib_location,
    grade_reading,
)
from scan_graph_trade.analysis.structure import Swing
from scan_graph_trade.analyzer import analyze_image
from scan_graph_trade.report import render_report


def test_stochastic_bounds():
    high = np.linspace(10, 20, 40)
    low = high - 2
    close = low + 1.5
    k, d = stochastic(high, low, close)
    assert np.isnan(k[12]) and 0 <= k[-1] <= 100
    assert np.isnan(d[14]) and 0 <= d[-1] <= 100


def test_regular_bullish_divergence():
    n = 40
    rsi = np.linspace(28, 60, n)
    macd = np.zeros(n)
    swings = [Swing(5, 10.0, "low"), Swing(16, 16.0, "high"), Swing(32, 8.0, "low")]
    found = detect_divergences(swings, rsi, macd, atr_value=1.0, n=n)
    assert any(s.vote > 0 and "RSI" in s.name and "cachée" not in s.name for s in found)


def test_unfilled_bullish_imbalance_near_price():
    high = np.array([10, 11, 14.0, 14.2, 14.0, 13.8], dtype=float)
    low = np.array([8, 9, 12.2, 12.4, 12.1, 12.0], dtype=float)
    close = np.array([9, 10, 13.5, 13.8, 13.0, 12.3], dtype=float)
    sigs = detect_imbalances(high, low, close, atr_value=1.0)
    assert sigs and sigs[0].vote > 0 and "haussier" in sigs[0].detail


def test_liquidity_sweep_under_low():
    n = 12
    high = np.full(n, 10.0)
    low = np.full(n, 8.0)
    close = np.full(n, 9.0)
    open_ = np.full(n, 8.8)
    low[-1] = 6.5
    close[-1] = 9.2
    open_[-1] = 8.4
    high[-1] = 9.4
    swings = [Swing(2, 8.0, "low"), Swing(6, 11.0, "high")]
    sig = detect_sweeps(high, low, close, open_, swings, atr_value=1.0)
    assert sig is not None and sig.vote > 0


def test_fib_golden_zone_is_a_buy_location():
    swings = [Swing(4, 100.0, "low"), Swing(20, 110.0, "high")]
    sig, retrace = fib_location(swings, price=104.5, atr_value=2.0)
    assert sig is not None and sig.vote > 0
    assert 0.45 <= retrace <= 0.68


def test_grade_rewards_a_clean_calibrated_chart():
    grade, score, _ = grade_reading(
        n=140, calibrated=True, pitch=8, n_swings=8, adx_value=28,
        factors=[type("F", (), {"vote": 0.8, "weight": 2.0})(), type("F", (), {"vote": 0.6, "weight": 1.2})()],
    )
    assert grade == "A" and score >= 82
    weak, _, _ = grade_reading(n=12, calibrated=False, pitch=2.5, n_swings=1, adx_value=None, factors=[])
    assert weak in ("C", "D")


def test_full_analysis_exposes_precision():
    res = analyze_image(draw_mt5(zigzag_series([60, -30, 60, -30, 60, -30, 60])), use_ocr=False)
    prec = res.analysis["precision"]
    assert prec["grade"] in ("A", "B", "C", "D")
    assert 0 <= prec["score"] <= 100
    assert prec["major_bias"] in ("haussière", "baissière", "range", "indéterminée")
    assert isinstance(prec["findings"], list) and prec["findings"]
    names = {f["name"] for f in res.analysis["factors"]}
    assert "Structure majeure" in names
    assert "PRÉCISION DE LECTURE" in render_report(res)
