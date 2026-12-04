"""Rapport texte professionnel généré à partir d'un ``AnalysisResult``.

Le format est volontairement sobre et aligné pour rester lisible dans un
terminal comme dans une sortie redirigée vers un fichier.
"""
from __future__ import annotations

from .labels import (
    BIAS_LABELS,
    CANDLE_PATTERN_LABELS,
    CHART_PATTERN_LABELS,
    DIRECTION_LABELS,
    STATUS_LABELS,
    TREND_LABELS,
)
from .models import AnalysisResult

RULE = "=" * 66
SECTION = "-" * 66


def _fmt(value: float | None, calibrated: bool, signed: bool = False) -> str:
    if value is None:
        return "—"
    magnitude = abs(value)
    if calibrated:
        decimals = 5 if magnitude < 10 else 2 if magnitude < 1000 else 0
    else:
        decimals = 1
    text = f"{value:+.{decimals}f}" if signed else f"{value:.{decimals}f}"
    return text if calibrated else f"{text} px"


def _percent(value: float | None) -> str:
    return "—" if value is None else f"{value:.2f} %"


def _bias_label(score: int) -> str:
    if score >= 60:
        return "ACHAT FORT"
    if score >= 20:
        return "ACHAT"
    if score <= -60:
        return "VENTE FORTE"
    if score <= -20:
        return "VENTE"
    return "NEUTRE"


def _section(title: str, body: list[str]) -> list[str]:
    return [f"\n{title}", SECTION, *body]


def _structure_lines(result: AnalysisResult) -> list[str]:
    trend = result.trend
    if trend is None:
        return ["Données insuffisantes pour lire la structure."]
    lines = [
        f"Tendance        : {TREND_LABELS.get(trend.direction, trend.direction)}"
        f" · force {trend.strength:.0%} · R² {trend.r2:.2f}",
    ]
    if trend.sequence:
        lines.append(f"Séquence        : {', '.join(trend.sequence)}")
    highs = [s for s in trend.swings if s.kind == "high"]
    lows = [s for s in trend.swings if s.kind == "low"]
    if highs:
        lines.append(f"Dernier sommet  : {_fmt(highs[-1].price, result.calibrated)} (#{highs[-1].index})")
    if lows:
        lines.append(f"Dernier creux   : {_fmt(lows[-1].price, result.calibrated)} (#{lows[-1].index})")
    if trend.events:
        lines.append("Cassures        : " + trend.events[0])
        for event in trend.events[1:]:
            lines.append("                  " + event)
    if not trend.swings:
        lines.append("Aucun pivot confirmé sur cette capture.")
    return lines


def _level_lines(result: AnalysisResult) -> list[str]:
    if not result.levels:
        return ["Aucun niveau confirmé (au moins deux touches)."]
    lines = []
    for level in result.levels:
        label = "Résistance" if level.kind == "resistance" else "Support   "
        lines.append(
            f"{label} {_fmt(level.price, result.calibrated):>14}"
            f"   {level.touches} touche(s)   force {level.strength:.0%}"
        )
    return lines


def _trendline_lines(result: AnalysisResult) -> list[str]:
    if not result.trendlines:
        return ["Aucune droite de tendance fiable (R² insuffisant)."]
    lines = []
    for line in result.trendlines:
        slope_label = "haussière" if line.slope > 0 else "baissière" if line.slope < 0 else "plate"
        kind = "Support   " if line.kind == "support" else "Résistance"
        status = "active" if line.status == "active" else "cassée"
        lines.append(
            f"{kind} {slope_label:<9} {_fmt(line.start_price, result.calibrated)} → "
            f"{_fmt(line.current, result.calibrated)}   {line.touches} touche(s)   "
            f"R² {line.r2:.2f}   {status}"
        )
    return lines


def _indicator_lines(result: AnalysisResult) -> list[str]:
    ind = result.indicators
    if ind is None:
        return ["Indicateurs indisponibles (pas assez de bougies)."]
    rsi_zone = "neutre"
    if ind.rsi14 is not None:
        rsi_zone = "surachat" if ind.rsi14 >= 70 else "survente" if ind.rsi14 <= 30 else "neutre"
    lines = [
        f"EMA 20          : {_fmt(ind.ema20, result.calibrated)}",
        f"EMA 50          : {_fmt(ind.ema50, result.calibrated)}",
        f"EMA 200         : {_fmt(ind.ema200, result.calibrated)}",
        "RSI 14          : " + ("—" if ind.rsi14 is None else f"{ind.rsi14:.1f} ({rsi_zone})"),
        f"MACD            : ligne {_fmt(ind.macd, result.calibrated, signed=True)}"
        f" · signal {_fmt(ind.macd_signal, result.calibrated, signed=True)}"
        f" · hist {_fmt(ind.macd_hist, result.calibrated, signed=True)}",
        f"ATR 14          : {_fmt(ind.atr14, result.calibrated)}",
        f"Bollinger       : sup {_fmt(ind.bb_upper, result.calibrated)}"
        f" · moy {_fmt(ind.bb_middle, result.calibrated)}"
        f" · inf {_fmt(ind.bb_lower, result.calibrated)}   ({_percent(ind.bb_width_pct)} de largeur)",
        f"Biais indicateurs : {ind.bias:+d}/100",
    ]
    for note in ind.notes:
        lines.append(f"  · {note}")
    return lines


def _chart_pattern_lines(result: AnalysisResult) -> list[str]:
    if not result.chart_patterns:
        return ["Aucune figure chartiste récente."]
    lines = []
    for pattern in result.chart_patterns:
        label = CHART_PATTERN_LABELS.get(pattern.name, pattern.name)
        direction = DIRECTION_LABELS.get(pattern.direction, pattern.direction)
        status = STATUS_LABELS.get(pattern.status, pattern.status)
        extra = ""
        if pattern.neckline is not None:
            extra += f" · col {_fmt(pattern.neckline, result.calibrated)}"
        if pattern.target is not None:
            extra += f" · objectif {_fmt(pattern.target, result.calibrated)}"
        lines.append(
            f"{label:<24} {direction:<9} {status:<13} confiance {pattern.confidence:.0%}{extra}"
        )
    return lines


def _candle_pattern_lines(result: AnalysisResult, last: int) -> list[str]:
    start = len(result.candles) - last if last else 0
    shown = [p for p in result.patterns if p.index >= start]
    if not shown:
        return ["Aucune figure en chandeliers sur la période."]
    lines = []
    for pattern in shown:
        label = CANDLE_PATTERN_LABELS.get(pattern.name, pattern.name)
        direction = DIRECTION_LABELS.get(pattern.direction, pattern.direction)
        lines.append(f"#{pattern.index:<4} {label:<22} {direction:<9} {pattern.confidence:.0%}")
    return lines


def _plan_lines(result: AnalysisResult) -> list[str]:
    plan = result.trade_plan
    if plan is None:
        return ["Plan de trade indisponible."]
    label = BIAS_LABELS.get(plan.bias, plan.bias)
    lines = [f"Biais           : {label} · force {plan.strength} · score {plan.score:+d}/100"]
    if plan.entry is not None:
        lines.append(f"Entrée          : {_fmt(plan.entry, result.calibrated)}")
    if plan.stop is not None:
        lines.append(
            f"Stop            : {_fmt(plan.stop, result.calibrated)}"
            f"   (risque {_percent(plan.risk_pct)})"
        )
    if plan.target1 is not None:
        lines.append(f"Objectif 1      : {_fmt(plan.target1, result.calibrated)}")
    if plan.target2 is not None:
        lines.append(f"Objectif 2      : {_fmt(plan.target2, result.calibrated)}")
    if plan.risk_reward is not None:
        lines.append(f"Ratio R:R       : {plan.risk_reward:.2f}")
    if plan.reasons:
        lines.append("Raisons         :")
        lines.extend(f"  + {reason}" for reason in plan.reasons)
    if plan.warnings:
        lines.append("Avertissements  :")
        lines.extend(f"  ! {warning}" for warning in plan.warnings)
    return lines


def format_report(result: AnalysisResult, last: int = 20) -> str:
    """Construit le rapport complet. `last` = 0 affiche toutes les figures en chandeliers."""
    instrument = (
        f"{result.symbol} · {result.timeframe}" if result.symbol and result.timeframe else "non détecté (OCR)"
    )
    plan = result.trade_plan
    score = plan.score if plan else result.score
    strength = plan.strength if plan else "faible"
    lines = [
        "SCAN GRAPH TRADE — RAPPORT D'ANALYSE",
        RULE,
        f"Source          : {result.source}",
        f"Profil          : {result.profile}",
        f"Instrument      : {instrument}",
        f"Bougies         : {len(result.candles)}"
        f" · axe des prix calibré : {'oui' if result.calibrated else 'non'}",
        f"Biais global    : {_bias_label(score)} · score {score:+d}/100 · force {strength}",
    ]
    lines += _section("STRUCTURE DE MARCHÉ", _structure_lines(result))
    lines += _section("NIVEAUX CLÉS (les plus proches)", _level_lines(result))
    lines += _section("DROITES DE TENDANCE", _trendline_lines(result))
    lines += _section("INDICATEURS", _indicator_lines(result))
    lines += _section("FIGURES CHARTISTES", _chart_pattern_lines(result))
    period = f"{last} dernières bougies" if last else "toutes les bougies"
    lines += _section(f"FIGURES EN CHANDELIERS ({period})", _candle_pattern_lines(result, last))
    lines += _section("PLAN DE TRADE", _plan_lines(result))
    lines += [
        "",
        SECTION,
        "Analyse générée automatiquement — outil d'aide à la décision,",
        "ne constitue pas un conseil en investissement.",
    ]
    return "\n".join(lines)
