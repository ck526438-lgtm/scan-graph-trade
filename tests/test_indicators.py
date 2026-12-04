import math

import numpy as np
from helpers import make_candles

from scan_graph_trade.analysis.indicators import atr, bollinger, compute_indicators, ema, rsi
from scan_graph_trade.models import Candle


def test_ema_is_seeded_with_sma():
    values = np.array([1, 2, 3, 4, 5], dtype=float)
    result = ema(values, 3)
    assert math.isnan(result[1])
    assert result[2] == 2.0
    assert abs(result[4] - 4.0) < 1e-9


def test_rsi_saturates_on_monotonic_series():
    assert rsi(np.arange(1, 40, dtype=float), 14) == 100.0
    assert rsi(np.arange(40, 1, -1, dtype=float), 14) == 0.0


def test_atr_equals_bar_range_when_no_gap():
    candles = [Candle(i, i, 100, 105, 95, 101, True) for i in range(20)]
    assert abs(atr(candles, 14) - 10.0) < 1e-9


def test_bollinger_is_flat_on_constant_series():
    upper, middle, lower = bollinger(np.full(25, 100.0), 20)
    assert upper == middle == lower == 100.0


def test_indicator_snapshot_on_uptrend():
    candles = make_candles([100 + i for i in range(60)])
    snapshot = compute_indicators(candles)
    assert snapshot is not None
    assert snapshot.ema20 > snapshot.ema50
    assert snapshot.rsi14 == 100.0
    assert snapshot.macd is not None and snapshot.macd_hist >= 0.0
    assert snapshot.bias > 0
    assert snapshot.notes


def test_indicator_snapshot_on_short_series():
    snapshot = compute_indicators(make_candles([100, 101]))
    assert snapshot is not None
    assert snapshot.ema20 is None
    assert snapshot.rsi14 is None
    assert compute_indicators([]) is None
