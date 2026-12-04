"""Synthèse opérationnelle : score global et plan de trade (entrée/stop/objectifs).

Le score agrège quatre sources indépendantes (structure, indicateurs, figures
chartistes, figures en chandeliers). Le plan n'est proposé que si le biais est
suffisamment net ; il s'appuie toujours sur un stop structurel (dernier pivot).
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from ..labels import CANDLE_PATTERN_LABELS, CHART_PATTERN_LABELS
from ..models import (
    Candle,
    ChartPattern,
    IndicatorSnapshot,
    Level,
    PatternMatch,
    TradePlan,
    TrendAssessment,
)

_DIRECTION_SIGN = {"bullish": 1.0, "bearish": -1.0, "neutral": 0.0, "up": 1.0, "down": -1.0}


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _net_direction(patterns: list) -> float:
    signals = [_DIRECTION_SIGN.get(pattern.direction, 0.0) * pattern.confidence for pattern in patterns]
    return float(_clamp(sum(signals), -1.0, 1.0))


def _strength_label(score: int) -> str:
    magnitude = abs(score)
    if magnitude >= 60:
        return "fort"
    if magnitude >= 35:
        return "modéré"
    return "faible"


def _atr_fallback(candles: list[Candle], indicators: IndicatorSnapshot | None) -> float:
    if indicators is not None and indicators.atr14:
        return float(indicators.atr14)
    recent = [c.range for c in candles[-14:]]
    if recent and np.mean(recent) > 0:
        return float(np.mean(recent))
    return max(abs(candles[-1].close) * 0.01, 1e-9)


def _candle_plan(
    bias: str, candles: list[Candle], trend: TrendAssessment | None, levels: list[Level],
    indicators: IndicatorSnapshot | None, chart_patterns: list[ChartPattern],
    candle_patterns: list[PatternMatch], score: int,
) -> TradePlan:
    entry = float(candles[-1].close)
    atr_value = _atr_fallback(candles, indicators)
    swings = trend.swings if trend else []
    is_long = bias == "long"

    if is_long:
        candidates = [s for s in swings if s.kind == "low" and s.price < entry]
        base = (
            max(candidates, key=lambda s: s.index).price
            if candidates
            else min(c.low for c in candles[-10:])
        )
        stop = base - 0.25 * atr_value
        if stop >= entry:
            stop = entry - 1.5 * atr_value
        if entry - stop < 0.5 * atr_value:
            stop = entry - 0.8 * atr_value
    else:
        candidates = [s for s in swings if s.kind == "high" and s.price > entry]
        base = (
            max(candidates, key=lambda s: s.index).price
            if candidates
            else max(c.high for c in candles[-10:])
        )
        stop = base + 0.25 * atr_value
        if stop <= entry:
            stop = entry + 1.5 * atr_value
        if stop - entry < 0.5 * atr_value:
            stop = entry + 0.8 * atr_value

    risk = abs(entry - stop)
    warnings: list[str] = []

    if is_long:
        obstacles = sorted(
            level.price for level in levels if level.kind == "resistance" and level.price > entry
        )
        reachable = [price for price in obstacles if price - entry >= 1.2 * risk]
        target1 = reachable[0] if reachable else entry + 2 * risk
        beyond = [price for price in obstacles if price > target1]
        target2 = beyond[0] if beyond else None
        if target2 is not None and target2 <= target1:
            target2 = None
        if obstacles and obstacles[0] - entry < 1.2 * risk:
            warnings.append("Résistance immédiate proche : potentiel limité avant l'objectif 1.")
    else:
        obstacles = sorted(
            (level.price for level in levels if level.kind == "support" and level.price < entry), reverse=True
        )
        reachable = [price for price in obstacles if entry - price >= 1.2 * risk]
        target1 = reachable[0] if reachable else entry - 2 * risk
        beyond = [price for price in obstacles if price < target1]
        target2 = beyond[0] if beyond else None
        if target2 is not None and target2 >= target1:
            target2 = None
        if obstacles and entry - obstacles[0] < 1.2 * risk:
            warnings.append("Support immédiat proche : potentiel limité avant l'objectif 1.")

    risk_reward = abs(target1 - entry) / risk if risk else None
    risk_pct = risk / abs(entry) * 100 if entry else None

    reasons: list[str] = []
    if trend is not None:
        if trend.direction == "up":
            reasons.append(f"Structure haussière (HH/HL), force {trend.strength:.0%}")
        elif trend.direction == "down":
            reasons.append(f"Structure baissière (LH/LL), force {trend.strength:.0%}")
    if indicators is not None:
        reasons.append(f"Biais des indicateurs : {indicators.bias:+d}/100")
    if chart_patterns:
        pattern = chart_patterns[0]
        label = CHART_PATTERN_LABELS.get(pattern.name, pattern.name)
        state = "confirmé" if pattern.status == "confirmed" else "en formation"
        reasons.append(f"{label} {state} (confiance {pattern.confidence:.0%})")
    recent_candles = [
        p for p in candle_patterns if p.index >= len(candles) - 10 and p.direction != "neutral"
    ]
    if recent_candles:
        pattern = recent_candles[-1]
        label = CANDLE_PATTERN_LABELS.get(pattern.name, pattern.name)
        reasons.append(f"{label} sur la bougie #{pattern.index}")

    if trend is not None and trend.direction == "range":
        warnings.append("Marché sans tendance claire : privilégier les bornes du range.")
    if indicators is not None and indicators.rsi14 is not None:
        if is_long and indicators.rsi14 >= 70:
            warnings.append("RSI en surachat : risque de correction avant l'objectif.")
        if not is_long and indicators.rsi14 <= 30:
            warnings.append("RSI en survente : risque de rebond avant l'objectif.")
    if indicators is not None and trend is not None:
        if (is_long and indicators.bias <= -20) or (not is_long and indicators.bias >= 20):
            warnings.append("Les indicateurs contredisent la structure : signal fragile.")
    opposite = [
        p for p in chart_patterns
        if (is_long and p.direction == "bearish") or (not is_long and p.direction == "bullish")
    ]
    if opposite:
        warnings.append("Une figure chartiste joue en sens inverse : prudence.")
    if risk_reward is not None and risk_reward < 1.5:
        warnings.append(f"Ratio risque/rendement faible ({risk_reward:.2f}).")

    return TradePlan(
        bias=bias,
        score=score,
        strength=_strength_label(score),
        entry=entry,
        stop=stop,
        target1=target1,
        target2=target2,
        risk_reward=risk_reward,
        risk_pct=risk_pct,
        reasons=reasons,
        warnings=warnings,
    )


def build_trade_plan(
    candles: list[Candle],
    trend: TrendAssessment | None,
    levels: list[Level],
    indicators: IndicatorSnapshot | None,
    chart_patterns: list[ChartPattern],
    candle_patterns: list[PatternMatch],
    calibrated: bool,
) -> TradePlan:
    """Construit le score global puis le plan de trade cohérent."""
    if len(candles) < 10:
        return TradePlan(
            bias="neutral", score=0, strength="faible",
            warnings=["Historique trop court pour une analyse fiable."],
        )

    structure_component = 0.0
    if trend is not None and trend.direction in {"up", "down"}:
        structure_component = 35 * _DIRECTION_SIGN[trend.direction] * trend.strength
    indicator_component = (indicators.bias * 0.30) if indicators else 0.0
    chart_component = 20 * _net_direction(chart_patterns)
    recent_candles = [p for p in candle_patterns if p.index >= len(candles) - 10]
    candle_component = 15 * _net_direction(recent_candles)
    score = round(_clamp(structure_component + indicator_component + chart_component + candle_component,
                         -100, 100))

    if score >= 20:
        bias = "long"
    elif score <= -20:
        bias = "short"
    else:
        bias = "neutral"

    warnings: list[str] = []
    if not calibrated:
        warnings.append("Axe des prix non calibré : niveaux exprimés en pixels (activez Tesseract).")
    if len(candles) < 30:
        warnings.append("Historique court : lecture moins fiable.")

    if bias == "neutral":
        reasons = []
        if trend is not None and trend.direction == "range":
            reasons.append("Aucune tendance directionnelle nette (range).")
        if indicators is not None:
            reasons.append(f"Biais des indicateurs : {indicators.bias:+d}/100")
        if chart_patterns:
            label = CHART_PATTERN_LABELS.get(chart_patterns[0].name, chart_patterns[0].name)
            reasons.append(f"Figure dominante : {label} ({chart_patterns[0].status})")
        warnings.append("Pas de configuration directionnelle nette : aucun trade recommandé.")
        return TradePlan(
            bias="neutral", score=score, strength=_strength_label(score),
            reasons=reasons, warnings=warnings,
        )

    plan = _candle_plan(
        bias, candles, trend, levels, indicators, chart_patterns, candle_patterns, score
    )
    return replace(plan, warnings=warnings + plan.warnings)
