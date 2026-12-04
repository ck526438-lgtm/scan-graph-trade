"""Supports et résistances : regroupement des pivots par proximité de prix.

Un niveau n'est retenu que s'il a été testé plusieurs fois. Sa force combine
le nombre de touches et la fraîcheur du dernier contact, ce qui évite de
mettre en avant un niveau oublié du marché.
"""
from __future__ import annotations

import numpy as np

from ..models import Candle, Level, SwingPoint


def _tolerance(candles: list[Candle], atr_value: float | None) -> float:
    last_close = abs(candles[-1].close) if candles else 0.0
    return max(0.4 * (atr_value or 0.0), 0.0002 * last_close, 1e-9)


def find_levels(
    candles: list[Candle],
    swings: list[SwingPoint],
    atr_value: float | None = None,
    max_levels: int = 6,
    min_touches: int = 2,
) -> list[Level]:
    """Regroupe les pivots proches en supports/résistances, du plus proche au plus loin."""
    if not candles or not swings:
        return []
    last_close = candles[-1].close
    last_index = len(candles) - 1
    tolerance = _tolerance(candles, atr_value)

    clusters: list[dict] = []
    for swing in sorted(swings, key=lambda s: s.price):
        if clusters and swing.price - clusters[-1]["prices"][-1] <= tolerance:
            clusters[-1]["prices"].append(swing.price)
            clusters[-1]["indices"].append(swing.index)
        else:
            clusters.append({"prices": [swing.price], "indices": [swing.index]})

    levels: list[Level] = []
    for cluster in clusters:
        touches = len(cluster["prices"])
        if touches < min_touches:
            continue
        price = float(np.mean(cluster["prices"]))
        age = last_index - max(cluster["indices"])
        recency = max(0.0, 1.0 - age / max(last_index, 1) * 2)
        strength = 0.65 * min(1.0, touches / 3) + 0.35 * recency
        levels.append(
            Level(
                price=price,
                kind="resistance" if price > last_close else "support",
                touches=touches,
                strength=float(min(1.0, strength)),
                last_index=int(max(cluster["indices"])),
            )
        )

    levels.sort(key=lambda level: abs(level.price - last_close))
    return levels[:max_levels]
