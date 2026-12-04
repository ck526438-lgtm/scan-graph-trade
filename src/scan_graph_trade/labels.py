"""Libellés français utilisés dans les rapports et le plan de trade."""
from __future__ import annotations

CANDLE_PATTERN_LABELS = {
    "doji": "Doji",
    "hammer": "Marteau",
    "shooting_star": "Étoile filante",
    "bullish_engulfing": "Avalement haussier",
    "bearish_engulfing": "Avalement baissier",
    "three_white_soldiers": "Trois soldats blancs",
    "three_black_crows": "Trois corbeaux noirs",
    "bullish_harami": "Harami haussier",
    "bearish_harami": "Harami baissier",
    "piercing_line": "Ligne de pénétration",
    "dark_cloud_cover": "Nuage noir",
    "morning_star": "Étoile du matin",
    "evening_star": "Étoile du soir",
}

CHART_PATTERN_LABELS = {
    "double_top": "Double sommet",
    "double_bottom": "Double creux",
    "head_and_shoulders": "Tête-épaules",
    "inverse_head_and_shoulders": "Tête-épaules inversée",
    "ascending_triangle": "Triangle ascendant",
    "descending_triangle": "Triangle descendant",
    "symmetrical_triangle": "Triangle symétrique",
}

TREND_LABELS = {"up": "haussière", "down": "baissière", "range": "range"}

BIAS_LABELS = {"long": "ACHAT", "short": "VENTE", "neutral": "NEUTRE"}

DIRECTION_LABELS = {
    "bullish": "haussier",
    "bearish": "baissier",
    "neutral": "neutre",
}

STATUS_LABELS = {"confirmed": "confirmée", "forming": "en formation"}
