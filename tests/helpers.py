"""Fabriques de bougies pour les tests d'analyse."""
from __future__ import annotations

from scan_graph_trade.models import Candle


def make_candles(closes: list[float], spread: float = 1.0) -> list[Candle]:
    """Bougies OHLC à partir d'une série de clôtures (open = clôture précédente)."""
    candles: list[Candle] = []
    previous = float(closes[0])
    for index, raw_close in enumerate(closes):
        close = float(raw_close)
        candles.append(
            Candle(
                index=index,
                x=index * 10,
                open=previous,
                high=max(previous, close) + spread,
                low=min(previous, close) - spread,
                close=close,
                bullish=close >= previous,
            )
        )
        previous = close
    return candles


def flat_candles(values: list[float]) -> list[Candle]:
    """Bougies sans mèche ni corps (utiles pour tester les figures chartistes)."""
    return [
        Candle(index=i, x=i * 10, open=float(v), high=float(v), low=float(v), close=float(v), bullish=True)
        for i, v in enumerate(values)
    ]
