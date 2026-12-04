"""Indicateurs techniques calculés à partir des bougies détectées.

Tout est réimplémenté en NumPy (aucune dépendance supplémentaire) afin de
rester utilisable avec des prix issus de l'OCR comme avec des coordonnées
pixel. Les indicateurs servent ensuite au score global et au plan de trade.
"""
from __future__ import annotations

from dataclasses import replace
from itertools import pairwise

import numpy as np

from ..models import Candle, IndicatorSnapshot


def ema(values: np.ndarray, period: int) -> np.ndarray:
    """Moyenne mobile exponentielle, amorcée par une SMA (comme la plupart des plateformes)."""
    values = np.asarray(values, dtype=float)
    out = np.full(values.size, np.nan)
    if values.size < period:
        return out
    out[period - 1] = float(np.mean(values[:period]))
    alpha = 2 / (period + 1)
    for i in range(period, values.size):
        out[i] = alpha * values[i] + (1 - alpha) * out[i - 1]
    return out


def sma(values: np.ndarray, period: int) -> np.ndarray:
    values = np.asarray(values, dtype=float)
    out = np.full(values.size, np.nan)
    if values.size >= period:
        cumsum = np.cumsum(np.insert(values, 0, 0.0))
        out[period - 1 :] = (cumsum[period:] - cumsum[:-period]) / period
    return out


def rsi(values: np.ndarray, period: int = 14) -> float | None:
    """RSI de Wilder (lissage exponentiel des gains/pertes moyens)."""
    values = np.asarray(values, dtype=float)
    if values.size <= period:
        return None
    diff = np.diff(values)
    gains = np.clip(diff, 0, None)
    losses = np.clip(-diff, 0, None)
    avg_gain = float(np.mean(gains[:period]))
    avg_loss = float(np.mean(losses[:period]))
    for gain, loss in zip(gains[period:], losses[period:], strict=False):
        avg_gain = (avg_gain * (period - 1) + gain) / period
        avg_loss = (avg_loss * (period - 1) + loss) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return float(100 - 100 / (1 + rs))


def atr(candles: list[Candle], period: int = 14) -> float | None:
    """Average True Range de Wilder — mesure de volatilité en unités de prix."""
    if len(candles) <= period:
        return None
    true_ranges = [
        max(cur.high - cur.low, abs(cur.high - prev.close), abs(cur.low - prev.close))
        for prev, cur in pairwise(candles)
    ]
    value = float(np.mean(true_ranges[:period]))
    for tr in true_ranges[period:]:
        value = (value * (period - 1) + tr) / period
    return value


def macd(values: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9):
    """MACD : (ligne, signal, histogramme) ou None si l'historique est trop court."""
    values = np.asarray(values, dtype=float)
    if values.size < slow + signal:
        return None
    line = ema(values, fast) - ema(values, slow)
    valid = line[~np.isnan(line)]
    signal_line = ema(valid, signal)
    if valid.size == 0 or np.isnan(signal_line[-1]):
        return None
    macd_value = float(valid[-1])
    signal_value = float(signal_line[-1])
    histogram = macd_value - signal_value
    if abs(histogram) < 1e-9 * max(abs(macd_value), abs(signal_value), 1e-12):
        histogram = 0.0  # élimine le bruit numérique (ex. série parfaitement linéaire)
    return macd_value, signal_value, histogram


def bollinger(values: np.ndarray, period: int = 20, mult: float = 2.0):
    """Bandes de Bollinger : (supérieure, moyenne, inférieure) ou None."""
    values = np.asarray(values, dtype=float)
    if values.size < period:
        return None
    window = values[-period:]
    middle = float(np.mean(window))
    deviation = float(np.std(window))
    return middle + mult * deviation, middle, middle - mult * deviation


def _bias_zones(
    rsi_value: float | None,
    close: float,
    bb_upper: float | None,
    bb_lower: float | None,
    bias: int,
    notes: list[str],
) -> int:
    """Ajuste le biais selon RSI et position dans les bandes de Bollinger."""
    if rsi_value is not None:
        bias += int(np.clip((rsi_value - 50) * 0.5, -12, 12))
        if rsi_value >= 70:
            notes.append(f"RSI en surachat ({rsi_value:.1f})")
        elif rsi_value <= 30:
            notes.append(f"RSI en survente ({rsi_value:.1f})")
    if bb_upper is not None and bb_lower is not None:
        width = bb_upper - bb_lower
        if width > 0:
            position = (close - bb_lower) / width
            if position > 1:
                bias += 10
                notes.append("Clôture au-dessus de la bande de Bollinger supérieure")
            elif position < 0:
                bias -= 10
                notes.append("Clôture sous la bande de Bollinger inférieure")
            elif position > 0.8:
                bias += 5
            elif position < 0.2:
                bias -= 5
    return bias


def compute_indicators(candles: list[Candle]) -> IndicatorSnapshot | None:
    """Calcule le tableau de bord d'indicateurs sur la dernière bougie."""
    if not candles:
        return None
    closes = np.array([c.close for c in candles], dtype=float)
    close = float(closes[-1])
    notes: list[str] = []
    bias = 0

    ema20 = ema50 = ema200 = None
    if closes.size >= 20:
        ema20 = float(ema(closes, 20)[-1])
    if closes.size >= 50:
        ema50 = float(ema(closes, 50)[-1])
    if closes.size >= 200:
        ema200 = float(ema(closes, 200)[-1])

    if ema20 is not None:
        if close > ema20:
            bias += 15
            notes.append("Clôture au-dessus de l'EMA 20")
        else:
            bias -= 15
            notes.append("Clôture sous l'EMA 20")
    if ema20 is not None and ema50 is not None:
        if ema20 > ema50:
            bias += 15
            notes.append("EMA 20 au-dessus de l'EMA 50")
        else:
            bias -= 15
            notes.append("EMA 20 sous l'EMA 50")
    if ema200 is not None:
        bias += 10 if close > ema200 else -10

    rsi_value = rsi(closes)
    macd_values = macd(closes)
    macd_line = macd_signal = macd_hist = None
    if macd_values is not None:
        macd_line, macd_signal, macd_hist = macd_values
        if macd_hist >= 0:
            bias += 20
            notes.append("MACD au-dessus de son signal")
        else:
            bias -= 20
            notes.append("MACD sous son signal")

    atr_value = atr(candles)

    bb_upper = bb_middle = bb_lower = None
    bb_width_pct = None
    bands = bollinger(closes)
    if bands is not None:
        bb_upper, bb_middle, bb_lower = bands
        if bb_middle:
            bb_width_pct = (bb_upper - bb_lower) / bb_middle * 100

    snapshot = IndicatorSnapshot(
        last_close=close,
        ema20=ema20,
        ema50=ema50,
        ema200=ema200,
        rsi14=rsi_value,
        macd=macd_line,
        macd_signal=macd_signal,
        macd_hist=macd_hist,
        atr14=atr_value,
        bb_upper=bb_upper,
        bb_middle=bb_middle,
        bb_lower=bb_lower,
        bb_width_pct=bb_width_pct,
        bias=0,
        notes=[],
    )
    bias = _bias_zones(rsi_value, close, bb_upper, bb_lower, bias, notes)
    if atr_value is not None and close:
        notes.append(f"Volatilité ATR : {atr_value / abs(close) * 100:.2f} % du prix")
    return replace(snapshot, bias=int(np.clip(bias, -100, 100)), notes=notes)
