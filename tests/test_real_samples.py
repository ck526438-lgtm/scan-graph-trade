"""Tests de non-régression sur de vraies captures MT5 (assets/samples/)."""
from pathlib import Path

import pytest

from scan_graph_trade.analyzer import analyze_file

SAMPLES = Path(__file__).resolve().parents[1] / "assets" / "samples"
EURUSD = SAMPLES / "mt5_eurusd_m5.png"


@pytest.mark.skipif(not EURUSD.exists(), reason="capture d'exemple absente")
def test_mt5_eurusd_m5_capture():
    res = analyze_file(EURUSD, use_ocr=False)
    assert res.profile == "mt5_green_on_black"
    assert 320 <= len(res.candles) <= 345  # ~332 bougies visibles
    bears = sum(not c.bullish for c in res.candles)
    assert 0.3 < bears / len(res.candles) < 0.5
    # la plus haute mèche (sommet, x≈1340, y=16 px) n'est pas tronquée par l'en-tête
    top = max(res.candles, key=lambda c: c.high)
    assert top.x > 1300 and top.high >= 751 - 17
    # aucune bougie dans la zone transparente à droite du graphique
    assert max(c.x for c in res.candles) < 1505
    assert len(res.patterns) < 0.3 * len(res.candles)
    # analyse technique complète
    assert res.trend is not None
    assert res.indicators is not None and res.indicators.atr14
    assert res.trade_plan is not None
    assert -100 <= res.score <= 100
    assert res.levels
    assert res.trendlines
    assert all(p.end_index < len(res.candles) for p in res.chart_patterns)
