"""Structure de marché : pivots, séquence HH/HL, tendance et cassures.

La structure est lue sur les extremums locaux (fractales) plutôt que sur les
bougies isolées : c'est la base de toute analyse chartiste sérieuse.
"""
from __future__ import annotations

import numpy as np

from ..models import Candle, SwingPoint, TrendAssessment


def find_swings(candles: list[Candle], left: int = 3, right: int = 3) -> list[SwingPoint]:
    """Extremums locaux confirmés : un sommet dépasse `left` bougies à gauche
    et est au moins égal aux `right` bougies à droite (symétrique pour les creux)."""
    swings: list[SwingPoint] = []
    for i in range(left, len(candles) - right):
        candle = candles[i]
        left_high = max(c.high for c in candles[i - left : i])
        right_high = max(c.high for c in candles[i + 1 : i + right + 1])
        left_low = min(c.low for c in candles[i - left : i])
        right_low = min(c.low for c in candles[i + 1 : i + right + 1])
        if candle.high >= left_high and candle.high > right_high:
            swings.append(SwingPoint(i, float(candle.high), "high"))
        if candle.low <= left_low and candle.low < right_low:
            swings.append(SwingPoint(i, float(candle.low), "low"))
    return swings


def _sequence(swings: list[SwingPoint]) -> list[str]:
    labels: list[str] = []
    last_high = last_low = None
    for swing in swings:
        if swing.kind == "high":
            if last_high is not None:
                labels.append("HH" if swing.price > last_high else "LH" if swing.price < last_high else "EH")
            last_high = swing.price
        else:
            if last_low is not None:
                labels.append("HL" if swing.price > last_low else "LL" if swing.price < last_low else "EL")
            last_low = swing.price
    return labels[-8:]


def _label_score(labels: list[str]) -> float:
    values = {"HH": 1.0, "HL": 1.0, "LH": -1.0, "LL": -1.0}
    usable = [values[label] for label in labels if label in values]
    return float(np.mean(usable)) if usable else 0.0


def _regression(values: np.ndarray) -> tuple[float, float]:
    """Pente par bougie et R² de la régression linéaire des clôtures."""
    if values.size < 3:
        return 0.0, 0.0
    x = np.arange(values.size, dtype=float)
    slope, intercept = np.polyfit(x, values, 1)
    predicted = slope * x + intercept
    variance = float(np.sum((values - np.mean(values)) ** 2))
    residual = float(np.sum((values - predicted) ** 2))
    r2 = 0.0 if variance == 0 else max(0.0, 1.0 - residual / variance)
    return float(slope), r2


def _break_label(kind: str, direction: str) -> str:
    if kind == "high":
        return {"up": "BOS haussier", "down": "CHoCH haussier"}.get(direction, "Cassure haussière")
    return {"down": "BOS baissier", "up": "CHoCH baissier"}.get(direction, "Cassure baissière")


def _events(candles: list[Candle], swings: list[SwingPoint], direction: str, atr_value: float) -> list[str]:
    """Cassures de structure récentes (BOS) et changements de caractère (CHoCH)."""
    buffer = 0.05 * atr_value if atr_value else 0.0
    found: list[tuple[int, str]] = []
    for swing in [s for s in swings if s.kind == "high"][-2:]:
        for offset, candle in enumerate(candles[swing.index + 1 :], start=swing.index + 1):
            if candle.close > swing.price + buffer:
                label = _break_label("high", direction)
                found.append((offset, f"{label} : cassure de {swing.price:.6g} (bougie #{offset})"))
                break
    for swing in [s for s in swings if s.kind == "low"][-2:]:
        for offset, candle in enumerate(candles[swing.index + 1 :], start=swing.index + 1):
            if candle.close < swing.price - buffer:
                label = _break_label("low", direction)
                found.append((offset, f"{label} : cassure de {swing.price:.6g} (bougie #{offset})"))
                break
    found.sort(key=lambda item: item[0])
    return [text for _, text in found[-4:]]


def assess_structure(candles: list[Candle], atr_value: float | None = None) -> TrendAssessment:
    """Synthèse de la structure : direction, force, pivots, séquences, cassures."""
    if len(candles) < 5:
        return TrendAssessment(direction="range", strength=0.0, r2=0.0, slope_per_candle=0.0)

    swings = find_swings(candles)
    labels = _sequence(swings)
    swing_score = _label_score(labels)

    closes = np.array([c.close for c in candles[-120:]], dtype=float)
    slope, r2 = _regression(closes)
    volatility = atr_value if atr_value else float(np.mean([c.range for c in candles[-20:]])) or 1.0
    normalized = slope / volatility if volatility else 0.0
    combined = 0.6 * swing_score + 0.4 * float(np.clip(normalized / 0.1, -1, 1))

    if combined > 0.15:
        direction = "up"
    elif combined < -0.15:
        direction = "down"
    else:
        direction = "range"
    strength = min(1.0, abs(combined) * 1.25) * (0.6 + 0.4 * min(1.0, r2))

    return TrendAssessment(
        direction=direction,
        strength=float(strength),
        r2=float(r2),
        slope_per_candle=float(slope),
        swings=swings,
        sequence=labels,
        events=_events(candles, swings, direction, volatility),
    )
