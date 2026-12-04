"""Pipeline complet : image → OCR → bougies → indicateurs → structure → plan de trade."""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from .analysis import (
    assess_structure,
    build_trade_plan,
    compute_indicators,
    detect_chart_patterns,
    find_levels,
    find_trendlines,
)
from .detection import CandleDetector, DetectorConfig, auto_profile, get_profile
from .models import AnalysisResult
from .ocr import calibrate_price_axis, extract_text, parse_instrument
from .patterns import detect_patterns


def load_image(path: str | Path) -> np.ndarray:
    data = np.fromfile(str(path), dtype=np.uint8)  # gère les chemins non-ASCII (Windows)
    img = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"Image illisible : {path}")
    return img


def analyze_image(image: np.ndarray, source: str = "<memory>", use_ocr: bool = True,
                  config: DetectorConfig | None = None, profile: str = "auto") -> AnalysisResult:
    """Analyse une capture. `profile` : "auto" (défaut) ou un nom de profil (ex. "mt5_green_on_black")."""
    if config is None:
        config = auto_profile(image) if profile == "auto" else get_profile(profile)
    calib = calibrate_price_axis(image) if use_ocr else None
    texts = extract_text(image) if use_ocr else []

    candles = CandleDetector(config).detect(image, to_price=calib)
    candle_patterns = detect_patterns(candles)
    indicators = compute_indicators(candles)
    atr_value = indicators.atr14 if indicators else None

    trend = assess_structure(candles, atr_value)
    levels = find_levels(candles, trend.swings, atr_value)
    trendlines = find_trendlines(candles, trend.swings, atr_value)
    chart_patterns = detect_chart_patterns(candles, trend.swings, trendlines, atr_value)
    plan = build_trade_plan(
        candles, trend, levels, indicators, chart_patterns, candle_patterns, calib is not None
    )
    symbol, timeframe = parse_instrument(texts)

    return AnalysisResult(
        source=source,
        candles=candles,
        patterns=candle_patterns,
        texts=texts,
        calibrated=calib is not None,
        profile=config.name,
        symbol=symbol,
        timeframe=timeframe,
        trend=trend,
        levels=levels,
        trendlines=trendlines,
        chart_patterns=chart_patterns,
        indicators=indicators,
        trade_plan=plan,
        score=plan.score,
        bias=plan.bias,
    )


def analyze_file(path: str | Path, **kwargs) -> AnalysisResult:
    return analyze_image(load_image(path), source=str(path), **kwargs)
