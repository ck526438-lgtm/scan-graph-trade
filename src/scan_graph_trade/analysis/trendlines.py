"""Droites de tendance et canaux : ajustement linéaire sur les derniers pivots.

Deux droites (support et résistance) délimitent un canal. Le statut indique si
la droite est encore respectée par la clôture courante ou déjà cassée.
"""
from __future__ import annotations

import numpy as np

from ..models import Candle, SwingPoint, Trendline


def _fit(points: list[SwingPoint]) -> tuple[float, float, float] | None:
    if len(points) < 2:
        return None
    x = np.array([p.index for p in points], dtype=float)
    y = np.array([p.price for p in points], dtype=float)
    if np.ptp(x) == 0:
        return None
    slope, intercept = np.polyfit(x, y, 1)
    predicted = slope * x + intercept
    variance = float(np.sum((y - np.mean(y)) ** 2))
    residual = float(np.sum((y - predicted) ** 2))
    r2 = 1.0 if variance == 0 else max(0.0, 1.0 - residual / variance)
    return float(slope), float(intercept), float(r2)


def _best_fit(extrema: list[SwingPoint], tolerance: float):
    """Cherche la fenêtre la plus large (6→3 pivots) offrant un ajustement fiable."""
    for size in (6, 5, 4):
        if len(extrema) < size:
            continue
        subset = extrema[-size:]
        fitted = _fit(subset)
        if fitted is None or fitted[2] < 0.4:
            continue
        slope, intercept, r2 = fitted
        near = sum(
            1 for point in extrema if abs(point.price - (slope * point.index + intercept)) <= tolerance
        )
        touches = max(len(subset), near)
        return subset, slope, intercept, r2, touches
    if len(extrema) >= 3:
        subset = extrema[-3:]
        fitted = _fit(subset)
        if fitted is not None and fitted[2] >= 0.6:
            slope, intercept, r2 = fitted
            return subset, slope, intercept, r2, 3
    return None


def find_trendlines(
    candles: list[Candle],
    swings: list[SwingPoint],
    atr_value: float | None = None,
    max_lines: int = 2,
) -> list[Trendline]:
    """Ajuste une droite sur les 6 derniers creux (support) et sommets (résistance)."""
    if len(candles) < 10 or not swings:
        return []
    last_index = len(candles) - 1
    last_close = candles[-1].close
    tolerance = max(0.35 * (atr_value or 0.0), 1e-9)

    lines: list[Trendline] = []
    for kind, extrema in (
        ("support", [s for s in swings if s.kind == "low"][-6:]),
        ("resistance", [s for s in swings if s.kind == "high"][-6:]),
    ):
        fitted = _best_fit(extrema, tolerance)
        if fitted is None:
            continue
        subset, slope, intercept, r2, touches = fitted
        current = slope * last_index + intercept
        broken = (
            kind == "support" and last_close < current - 0.1 * tolerance
        ) or (
            kind == "resistance" and last_close > current + 0.1 * tolerance
        )
        lines.append(
            Trendline(
                kind=kind,
                start_index=subset[0].index,
                end_index=subset[-1].index,
                start_price=float(subset[0].price),
                end_price=float(subset[-1].price),
                slope=slope,
                touches=int(touches),
                r2=r2,
                current=float(current),
                status="broken" if broken else "active",
            )
        )

    lines.sort(key=lambda line: (line.status == "active", line.touches, line.r2), reverse=True)
    return lines[:max_lines]
