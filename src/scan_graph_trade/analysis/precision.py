"""Lecture de précision « desk » : structure majeure, momentum, liquidité, emplacement.

Chaque fonction est déterministe et ne dépend que des bougies déjà extraites.
Le score renvoyé plus loin mesure la **qualité de la lecture** (capture + concordance),
pas une probabilité de gain.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .indicators import last, stochastic
from .structure import Swing, zigzag


@dataclass
class ProSignal:
    name: str
    vote: float  # -1 … +1
    weight: float
    detail: str


@dataclass
class PrecisionReading:
    grade: str  # A | B | C | D
    score: float  # 0-100, qualité de la lecture
    headline: str
    major_bias: str
    location: str  # premium | discount | équilibre | —
    stochastic_k: float | None
    stochastic_d: float | None
    fib_retracement: float | None
    findings: list[str] = field(default_factory=list)


def _clip(x: float) -> float:
    return float(np.clip(x, -1.0, 1.0))


def _at(series: np.ndarray, index: int) -> float | None:
    """Valeur définie la plus proche de `index` (en remontant quelques bougies)."""
    if len(series) == 0:
        return None
    i = min(max(index, 0), len(series) - 1)
    for j in range(i, max(-1, i - 4), -1):
        v = series[j]
        if not np.isnan(v):
            return float(v)
    return None


def major_structure(high: np.ndarray, low: np.ndarray, atr_value: float) -> tuple[str, list[Swing]]:
    """Zigzag lent (≈ 2,8 ATR) : le biais que retiendrait un graphique supérieur."""
    swings = zigzag(high, low, threshold=max(2.8 * atr_value, 1e-9))
    labels = [s.label for s in swings if s.label][-4:]
    if len([s for s in swings if s.label]) < 2:
        return "indéterminée", swings
    up = sum(lb in ("HH", "HL") for lb in labels)
    dn = sum(lb in ("LH", "LL") for lb in labels)
    if up >= dn + 2:
        bias = "haussière"
    elif dn >= up + 2:
        bias = "baissière"
    else:
        bias = "range"
    return bias, swings


def _pair(swings: list[Swing], kind: str) -> tuple[Swing, Swing] | None:
    picked = [s for s in swings if s.kind == kind]
    if len(picked) < 2:
        return None
    return picked[-2], picked[-1]


def detect_divergences(swings: list[Swing], rsi_s: np.ndarray, macd_hist: np.ndarray,
                       atr_value: float, n: int) -> list[ProSignal]:
    """Divergences régulières (retournement) et cachées (continuation), RSI puis MACD."""
    out: list[ProSignal] = []
    specs = (("RSI", rsi_s, 3.0), ("MACD", macd_hist, 0.0))
    for indicator, series, min_delta in specs:
        if series is None or len(series) < 20:
            continue
        for kind, direction, price_cmp, ind_cmp, hidden in (
            ("low", "bullish", "lt", "gt", False),   # prix LL, indicateur HL
            ("high", "bearish", "gt", "lt", False),  # prix HH, indicateur LH
            ("low", "bullish", "gt", "lt", True),    # prix HL, indicateur LL (cachée)
            ("high", "bearish", "lt", "gt", True),   # prix LH, indicateur HH
        ):
            pair = _pair(swings, kind)
            if pair is None:
                continue
            a, b = pair
            if b.index < n - 25:  # trop ancienne pour peser sur le prix actuel
                continue
            pa, pb = _at(series, a.index), _at(series, b.index)
            if pa is None or pb is None:
                continue
            price_ok = (b.price < a.price - 0.35 * atr_value) if price_cmp == "lt" else (
                b.price > a.price + 0.35 * atr_value)
            ind_ok = (pb > pa + min_delta) if ind_cmp == "gt" else (pb < pa - min_delta)
            if indicator == "MACD":
                scale = max(abs(pa), abs(pb), 1e-9)
                ind_ok = (pb > pa + 0.15 * scale) if ind_cmp == "gt" else (pb < pa - 0.15 * scale)
            if not (price_ok and ind_ok):
                continue
            vote = 0.8 if direction == "bullish" else -0.8
            if hidden:
                vote *= 0.7
                label = "Divergence cachée"
                weight = 1.0
            else:
                label = "Divergence"
                weight = 1.45
            sens = "haussière" if direction == "bullish" else "baissière"
            detail = (f"{label} {indicator} {sens} : le prix fait "
                      f"{'un plus bas' if kind == 'low' else 'un plus haut'} "
                      f"{'plus haut' if price_cmp == 'gt' else 'plus bas'} "
                      f"alors que {indicator} ne confirme pas")
            out.append(ProSignal(f"{label} {indicator}", _clip(vote), weight, detail))
            break  # une divergence par indicateur, la plus structurelle d'abord (régulière)
        if len(out) >= 2:
            break
    return out[:2]


def detect_sweeps(high: np.ndarray, low: np.ndarray, close: np.ndarray, open_: np.ndarray,
                  swings: list[Swing], atr_value: float) -> ProSignal | None:
    """Mèche qui prend la liquidité au-delà d'un pivot puis clôture à l'intérieur."""
    n = len(close)
    if n < 8 or not swings:
        return None
    start = max(1, n - 6)
    best: ProSignal | None = None
    for i in range(start, n):
        prior_h = [s for s in swings if s.kind == "high" and s.index < i - 1]
        prior_l = [s for s in swings if s.kind == "low" and s.index < i - 1]
        if prior_h:
            ref = prior_h[-1].price
            if high[i] > ref + 0.12 * atr_value and close[i] < ref and close[i] <= open_[i]:
                best = ProSignal(
                    "Liquidité", -0.85, 1.35,
                    "Balayage de liquidité au-dessus du dernier sommet, clôture rejetée (pression vendeuse)",
                )
        if prior_l:
            ref = prior_l[-1].price
            if low[i] < ref - 0.12 * atr_value and close[i] > ref and close[i] >= open_[i]:
                best = ProSignal(
                    "Liquidité", 0.85, 1.35,
                    "Balayage de liquidité sous le dernier creux, clôture rejetée (pression acheteuse)",
                )
    return best


def detect_imbalances(high: np.ndarray, low: np.ndarray, close: np.ndarray,
                      atr_value: float) -> list[ProSignal]:
    """Fair value gaps non comblés, seulement s'ils sont encore proches du prix."""
    n = len(close)
    if n < 5:
        return []
    price = float(close[-1])
    found: list[ProSignal] = []
    for i in range(2, n):
        gap = 0.08 * atr_value
        if low[i] > high[i - 2] + gap:
            lo, hi, direction, vote = float(high[i - 2]), float(low[i]), "haussier", 0.6
        elif high[i] < low[i - 2] - gap:
            lo, hi, direction, vote = float(high[i]), float(low[i - 2]), "baissier", -0.6
        else:
            continue
        later_lo = low[i + 1 :] if i + 1 < n else np.array([])
        later_hi = high[i + 1 :] if i + 1 < n else np.array([])
        filled = False
        if len(later_lo):
            if direction == "haussier" and np.min(later_lo) <= lo:
                filled = True
            if direction == "baissier" and np.max(later_hi) >= hi:
                filled = True
        if filled:
            continue
        if not (lo - 0.4 * atr_value <= price <= hi + 0.4 * atr_value):
            continue
        inside = lo <= price <= hi
        detail = (f"Déséquilibre {direction} non comblé "
                  f"{'touché par le prix' if inside else 'tout proche'} "
                  f"(zone {lo:.6g} – {hi:.6g})")
        found.append(ProSignal("Déséquilibre", vote, 0.85, detail))
    return found[-1:]


def detect_order_block(open_: np.ndarray, high: np.ndarray, low: np.ndarray, close: np.ndarray,
                       atr_value: float) -> ProSignal | None:
    """Dernière bougie opposée avant une impulsion, si le prix est revenu dans la zone."""
    n = len(close)
    price = float(close[-1])
    body = np.abs(close - open_)
    for i in range(n - 1, max(2, n - 18), -1):
        impulse = body[i] >= 1.15 * atr_value
        if not impulse:
            continue
        bullish = close[i] > open_[i]
        j = None
        for k in range(i - 1, max(-1, i - 5), -1):
            if bullish and close[k] < open_[k]:
                j = k
                break
            if not bullish and close[k] > open_[k]:
                j = k
                break
        if j is None:
            continue
        lo, hi = float(min(open_[j], close[j])), float(max(open_[j], close[j]))
        # invalidé si le prix a traversé la zone dans le mauvais sens après l'impulsion
        if bullish and np.min(low[i:]) < lo - 0.15 * atr_value:
            continue
        if not bullish and np.max(high[i:]) > hi + 0.15 * atr_value:
            continue
        if not (lo - 0.25 * atr_value <= price <= hi + 0.25 * atr_value):
            continue
        if bullish:
            return ProSignal("Order block", 0.75, 1.15,
                             "Prix sur l'order block haussier (dernière bougie vendeuse avant l'impulsion)")
        return ProSignal("Order block", -0.75, 1.15,
                         "Prix sous l'order block baissier (dernière bougie acheteuse avant l'impulsion)")
    return None


def fib_location(swings: list[Swing], price: float, atr_value: float) -> tuple[ProSignal | None, float | None]:
    """Retracement du dernier élan. La zone 50–62 % est l'emplacement de précision."""
    highs = [s for s in swings if s.kind == "high"]
    lows = [s for s in swings if s.kind == "low"]
    if not highs or not lows:
        return None, None
    hi, lo = highs[-1], lows[-1]
    span = abs(hi.price - lo.price)
    if span < 2.0 * atr_value:
        return None, None
    if hi.index > lo.index:
        # élan haussier, retracement depuis le sommet
        retrace = (hi.price - price) / span
        direction = "bullish"
    else:
        retrace = (price - lo.price) / span
        direction = "bearish"
    retrace = float(np.clip(retrace, -0.5, 1.5))
    if 0.45 <= retrace <= 0.68:
        vote = 0.72 if direction == "bullish" else -0.72
        detail = (f"Prix dans la zone dorée de Fibonacci "
                  f"({retrace:.0%} de retracement de l'élan "
                  f"{'haussier' if direction == 'bullish' else 'baissier'})")
        return ProSignal("Fibonacci", vote, 1.2, detail), retrace
    if retrace <= 0.12:
        vote = -0.28 if direction == "bullish" else 0.28
        detail = (f"Prix étiré en fin d'élan "
                  f"({'haussier' if direction == 'bullish' else 'baissier'}, retracement {retrace:.0%}) "
                  f": emplacement moins précis")
        return ProSignal("Fibonacci", vote, 0.55, detail), retrace
    return None, retrace


def premium_discount(major: list[Swing], price: float, atr_value: float) -> tuple[ProSignal | None, str]:
    highs = [s.price for s in major if s.kind == "high"]
    lows = [s.price for s in major if s.kind == "low"]
    if not highs or not lows:
        return None, "—"
    top, bot = max(highs[-2:]), min(lows[-2:])
    if top - bot < 1.5 * atr_value:
        return None, "équilibre"
    mid = (top + bot) / 2
    if price > mid + 0.15 * atr_value:
        return ProSignal("Premium / discount", -0.42, 0.75,
                         "Prix en zone premium du range majeur (les ventes y sont mieux placées)"), "premium"
    if price < mid - 0.15 * atr_value:
        return ProSignal("Premium / discount", 0.42, 0.75,
                         "Prix en zone discount du range majeur (les achats y sont mieux placés)"), "discount"
    return None, "équilibre"


def stochastic_signal(k: np.ndarray, d: np.ndarray, adx_value: float | None,
                      trend_direction: str) -> ProSignal | None:
    kv, dv = last(k), last(d)
    if kv is None:
        return None
    prev = _at(k, len(k) - 2)
    trending = adx_value is not None and adx_value >= 22 and trend_direction in ("haussière", "baissière")
    if trending:
        if trend_direction == "haussière" and kv >= 68:
            return ProSignal("Stochastique", 0.45, 0.8,
                             f"Stochastique {kv:.0f} élevé dans une tendance haussière : momentum, pas un sommet")
        if trend_direction == "baissière" and kv <= 32:
            return ProSignal("Stochastique", -0.45, 0.8,
                             f"Stochastique {kv:.0f} bas dans une tendance baissière : momentum vendeur")
        return None
    if kv >= 80 and (prev is None or kv < prev):
        return ProSignal("Stochastique", -0.5, 0.8, f"Stochastique {kv:.0f} : surachat hors tendance")
    if kv <= 20 and (prev is None or kv > prev):
        return ProSignal("Stochastique", 0.5, 0.8, f"Stochastique {kv:.0f} : survente hors tendance")
    if dv is not None and abs(kv - dv) < 3 and 45 <= kv <= 55:
        return None
    return None


def professional_signals(high, low, close, open_, atr_value, rsi_s, macd_hist, swings,
                         adx_value, trend_direction) -> tuple[list[ProSignal], dict]:
    """Signaux pro + contexte (biais majeur, emplacement, fib, stoch)."""
    bias, major = major_structure(high, low, atr_value)
    signals: list[ProSignal] = []
    if bias == "haussière":
        signals.append(ProSignal(
            "Structure majeure", 0.75, 1.35,
            "Structure majeure haussière (sommets et creux ascendants sur le zigzag lent)"))
    elif bias == "baissière":
        signals.append(ProSignal(
            "Structure majeure", -0.75, 1.35,
            "Structure majeure baissière (sommets et creux descendants sur le zigzag lent)"))
    elif bias == "range":
        signals.append(ProSignal(
            "Structure majeure", 0.0, 0.4,
            "Structure majeure en range : pas de biais supérieur clair"))

    signals.extend(detect_divergences(swings, rsi_s, macd_hist, atr_value, len(close)))
    sweep = detect_sweeps(high, low, close, open_, swings, atr_value)
    if sweep:
        signals.append(sweep)
    signals.extend(detect_imbalances(high, low, close, atr_value))
    ob = detect_order_block(open_, high, low, close, atr_value)
    if ob:
        signals.append(ob)
    fib, retrace = fib_location(swings, float(close[-1]), atr_value)
    if fib:
        signals.append(fib)
    prem, location = premium_discount(major or swings, float(close[-1]), atr_value)
    if prem:
        signals.append(prem)
    k, d = stochastic(high, low, close)
    st = stochastic_signal(k, d, adx_value, trend_direction)
    if st:
        signals.append(st)

    # En l'absence de tendance, on n'autorise un vote fort que pour liquidité et divergence
    # (ce sont de vrais déclencheurs) : le reste ne doit pas fabriquer un signal dans un range.
    if trend_direction == "range":
        calmed: list[ProSignal] = []
        for s in signals:
            if s.name.startswith("Divergence") or s.name == "Liquidité":
                calmed.append(s)
            elif abs(s.vote) < 0.05:
                calmed.append(s)
            else:
                calmed.append(ProSignal(s.name, s.vote * 0.35, s.weight * 0.5, s.detail))
        signals = calmed

    ctx = {
        "major_bias": bias,
        "location": location,
        "fib_retracement": None if retrace is None else round(float(retrace), 3),
        "stochastic_k": None if last(k) is None else round(last(k), 1),
        "stochastic_d": None if last(d) is None else round(last(d), 1),
        "findings": [s.detail for s in signals if abs(s.vote) >= 0.2],
    }
    return signals, ctx


def grade_reading(*, n: int, calibrated: bool, pitch: float | None, n_swings: int,
                  adx_value: float | None, factors: list) -> tuple[str, float, str]:
    """Note A–D : qualité des données et concordance des facteurs, pas un taux de gain."""
    score = 22.0
    if calibrated:
        score += 16
    if n >= 120:
        score += 16
    elif n >= 80:
        score += 13
    elif n >= 50:
        score += 9
    elif n >= 30:
        score += 5
    if pitch is None:
        score += 4
    elif pitch >= 6:
        score += 12
    elif pitch >= 4:
        score += 8
    else:
        score += 2
    if n_swings >= 6:
        score += 8
    elif n_swings >= 3:
        score += 5
    if adx_value is not None:
        score += 5
    pos = sum(getattr(f, "weight", 0.0) for f in factors if getattr(f, "vote", 0.0) > 0.12)
    neg = sum(getattr(f, "weight", 0.0) for f in factors if getattr(f, "vote", 0.0) < -0.12)
    agreement = max(pos, neg) / (pos + neg) if pos + neg else 0.35
    score += 18 * agreement
    if len(factors) >= 6:
        score += 4
    score = round(float(min(100.0, score)), 1)
    grade = "A" if score >= 82 else "B" if score >= 68 else "C" if score >= 52 else "D"
    headline = {
        "A": "Lecture précise : capture exploitable et outils concordants.",
        "B": "Lecture solide : le contexte est lisible, quelques réserves mineures.",
        "C": "Lecture moyenne : utilisable, mais confirmez le niveau avant d'agir.",
        "D": "Lecture fragile : trop peu de bougies, axe illisible ou signaux contradictoires.",
    }[grade]
    return grade, score, headline


# réexport utile aux tests qui veulent étiqueter des pivots bruts
__all__ = [
    "PrecisionReading",
    "ProSignal",
    "detect_divergences",
    "detect_imbalances",
    "detect_order_block",
    "detect_sweeps",
    "fib_location",
    "grade_reading",
    "major_structure",
    "professional_signals",
]
