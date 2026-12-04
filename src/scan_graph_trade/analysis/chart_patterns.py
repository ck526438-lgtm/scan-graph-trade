"""Figures chartistes : doubles sommets/creux, tête-épaules, triangles.

Les figures sont déduites des pivots (et des droites de tendance pour les
triangles). Seules les figures récentes sont conservées ; une figure est dite
« confirmée » quand la clôture a franchi sa ligne de cou.
"""
from __future__ import annotations

from ..models import Candle, ChartPattern, SwingPoint, Trendline


def _between(candles: list[Candle], first: int, last: int, attribute: str) -> float:
    values = [getattr(candle, attribute) for candle in candles[first : last + 1]]
    return float(min(values) if attribute == "low" else max(values))


def _double_top(candles: list[Candle], highs: list[SwingPoint], tolerance: float, atr_value: float):
    for j in range(len(highs) - 1, 0, -1):
        second = highs[j]
        for i in range(j - 1, max(j - 6, -1), -1):
            first = highs[i]
            if second.index - first.index < 5 or abs(second.price - first.price) > tolerance:
                continue
            between_high = _between(candles, first.index, second.index, "high")
            if between_high > max(first.price, second.price) + tolerance:
                continue  # un sommet intermédiaire plus haut invalide le double sommet
            neckline = _between(candles, first.index, second.index, "low")
            depth = (first.price + second.price) / 2 - neckline
            if depth < 1.2 * atr_value:
                continue
            after = [c.close for c in candles[second.index + 1 :]]
            confirmed = bool(after) and min(after) < neckline
            if not confirmed and len(candles) - 1 - second.index > 60:
                continue
            confidence = 0.55 + 0.2 * (1 - abs(second.price - first.price) / tolerance)
            confidence += 0.2 if confirmed else 0.0
            return ChartPattern(
                "double_top", "reversal", "bearish", first.index, second.index,
                "confirmed" if confirmed else "forming", min(0.95, confidence),
                neckline=neckline, target=neckline - depth,
            )
    return None


def _double_bottom(candles: list[Candle], lows: list[SwingPoint], tolerance: float, atr_value: float):
    for j in range(len(lows) - 1, 0, -1):
        second = lows[j]
        for i in range(j - 1, max(j - 6, -1), -1):
            first = lows[i]
            if second.index - first.index < 5 or abs(second.price - first.price) > tolerance:
                continue
            between_low = _between(candles, first.index, second.index, "low")
            if between_low < min(first.price, second.price) - tolerance:
                continue  # un creux intermédiaire plus bas invalide le double creux
            neckline = _between(candles, first.index, second.index, "high")
            depth = neckline - (first.price + second.price) / 2
            if depth < 1.2 * atr_value:
                continue
            after = [c.close for c in candles[second.index + 1 :]]
            confirmed = bool(after) and max(after) > neckline
            if not confirmed and len(candles) - 1 - second.index > 60:
                continue
            confidence = 0.55 + 0.2 * (1 - abs(second.price - first.price) / tolerance)
            confidence += 0.2 if confirmed else 0.0
            return ChartPattern(
                "double_bottom", "reversal", "bullish", first.index, second.index,
                "confirmed" if confirmed else "forming", min(0.95, confidence),
                neckline=neckline, target=neckline + depth,
            )
    return None


def _head_and_shoulders(candles: list[Candle], highs: list[SwingPoint], tolerance: float, atr_value: float):
    if len(highs) < 3:
        return None
    for k in range(len(highs) - 1, 1, -1):
        right, head, left = highs[k], highs[k - 1], highs[k - 2]
        if head.price <= max(left.price, right.price) + 0.4 * atr_value:
            continue
        if abs(left.price - right.price) > 1.2 * tolerance:
            continue
        if head.index - left.index < 4 or right.index - head.index < 4:
            continue
        neckline = (
            _between(candles, left.index, head.index, "low")
            + _between(candles, head.index, right.index, "low")
        ) / 2
        if min(left.price, right.price) - neckline < 1.2 * atr_value:
            continue
        after = [c.close for c in candles[right.index + 1 :]]
        confirmed = bool(after) and min(after) < neckline
        if not confirmed and len(candles) - 1 - right.index > 60:
            continue
        confidence = 0.62 + (0.15 if confirmed else 0.0)
        confidence += 0.1 * min(1.0, (head.price - neckline) / (3 * atr_value))
        return ChartPattern(
            "head_and_shoulders", "reversal", "bearish", left.index, right.index,
            "confirmed" if confirmed else "forming", min(0.95, confidence),
            neckline=neckline, target=neckline - (head.price - neckline),
        )
    return None


def _inverse_head_and_shoulders(
    candles: list[Candle], lows: list[SwingPoint], tolerance: float, atr_value: float
):
    if len(lows) < 3:
        return None
    for k in range(len(lows) - 1, 1, -1):
        right, head, left = lows[k], lows[k - 1], lows[k - 2]
        if head.price >= min(left.price, right.price) - 0.4 * atr_value:
            continue
        if abs(left.price - right.price) > 1.2 * tolerance:
            continue
        if head.index - left.index < 4 or right.index - head.index < 4:
            continue
        neckline = (
            _between(candles, left.index, head.index, "high")
            + _between(candles, head.index, right.index, "high")
        ) / 2
        if neckline - max(left.price, right.price) < 1.2 * atr_value:
            continue
        after = [c.close for c in candles[right.index + 1 :]]
        confirmed = bool(after) and max(after) > neckline
        if not confirmed and len(candles) - 1 - right.index > 60:
            continue
        confidence = 0.62 + (0.15 if confirmed else 0.0)
        confidence += 0.1 * min(1.0, (neckline - head.price) / (3 * atr_value))
        return ChartPattern(
            "inverse_head_and_shoulders", "reversal", "bullish", left.index, right.index,
            "confirmed" if confirmed else "forming", min(0.95, confidence),
            neckline=neckline, target=neckline + (neckline - head.price),
        )
    return None


def _line_value(line: Trendline, index: int) -> float:
    return line.end_price + line.slope * (index - line.end_index)


def _triangle(trendlines: list[Trendline], candles: list[Candle], atr_value: float):
    support = next((line for line in trendlines if line.kind == "support"), None)
    resistance = next((line for line in trendlines if line.kind == "resistance"), None)
    if support is None or resistance is None:
        return None

    start = max(support.start_index, resistance.start_index)
    upper_start = _line_value(resistance, start)
    lower_start = _line_value(support, start)
    if upper_start <= lower_start:
        return None
    width_then = upper_start - lower_start
    width_now = resistance.current - support.current
    if width_now <= 0 or width_now >= 0.75 * width_then:
        return None

    flat = 0.02 * atr_value
    rising_support = support.slope > flat
    falling_support = support.slope < -flat
    rising_resistance = resistance.slope > flat
    falling_resistance = resistance.slope < -flat

    if rising_support and not rising_resistance and not falling_resistance:
        name, bias = "ascending_triangle", "bullish"
    elif falling_resistance and not rising_support and not falling_support:
        name, bias = "descending_triangle", "bearish"
    elif rising_support and falling_resistance:
        name, bias = "symmetrical_triangle", "neutral"
    else:
        return None

    last_close = candles[-1].close
    status, direction, neckline, target = "forming", bias, None, None
    if last_close > resistance.current:
        status, direction = "confirmed", "bullish"
        neckline, target = resistance.current, resistance.current + width_now
    elif last_close < support.current:
        status, direction = "confirmed", "bearish"
        neckline, target = support.current, support.current - width_now

    confidence = 0.55 + (0.15 if status == "confirmed" else 0.0) + 0.1 * min(1.0, width_then / width_now - 1)
    return ChartPattern(
        name, "continuation", direction, min(support.start_index, resistance.start_index),
        max(support.end_index, resistance.end_index), status, min(0.95, confidence),
        neckline=neckline, target=target,
    )


def _still_valid(pattern: ChartPattern, candles: list[Candle]) -> bool:
    """Écarte les figures invalidées par le prix (cassure ratée, retour sous la ligne de cou)."""
    last_close = candles[-1].close
    if pattern.category == "reversal":
        window = candles[pattern.start_index : pattern.end_index + 1]
        if pattern.direction == "bullish" and last_close < min(c.low for c in window):
            return False
        if pattern.direction == "bearish" and last_close > max(c.high for c in window):
            return False
    if pattern.status == "confirmed" and pattern.neckline is not None:
        if pattern.direction == "bullish" and last_close < pattern.neckline:
            return False
        if pattern.direction == "bearish" and last_close > pattern.neckline:
            return False
    return True


def _overlap(first: ChartPattern, second: ChartPattern) -> bool:
    return first.start_index <= second.end_index and second.start_index <= first.end_index


def detect_chart_patterns(
    candles: list[Candle],
    swings: list[SwingPoint],
    trendlines: list[Trendline],
    atr_value: float | None = None,
    max_age: int = 100,
) -> list[ChartPattern]:
    """Détecte les figures chartistes récentes, triées par confiance décroissante."""
    if len(candles) < 20 or not swings:
        return []
    tolerance = max(0.6 * (atr_value or 0.0), 1e-9)
    volatility = max(atr_value or 0.0, float(candles[-1].close) * 0.001, 1e-9)

    highs = [s for s in swings if s.kind == "high"]
    lows = [s for s in swings if s.kind == "low"]
    candidates = [
        _double_top(candles, highs, tolerance, volatility),
        _double_bottom(candles, lows, tolerance, volatility),
        _head_and_shoulders(candles, highs, tolerance, volatility),
        _inverse_head_and_shoulders(candles, lows, tolerance, volatility),
        _triangle(trendlines, candles, volatility),
    ]

    last_index = len(candles) - 1
    patterns = [
        pattern for pattern in candidates
        if pattern is not None and last_index - pattern.end_index <= max_age
    ]
    patterns = [pattern for pattern in patterns if _still_valid(pattern, candles)]
    patterns.sort(key=lambda pattern: pattern.confidence, reverse=True)

    kept: list[ChartPattern] = []
    for pattern in patterns:
        if pattern.category == "reversal" and any(
            other.category == "reversal"
            and other.direction == pattern.direction
            and _overlap(other, pattern)
            for other in kept
        ):
            continue
        kept.append(pattern)
    return kept
