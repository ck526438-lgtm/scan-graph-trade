"""Structures de données partagées par tout le pipeline."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class Candle:
    """Une bougie détectée, en coordonnées pixel (y=0 en haut de l'image).

    Les valeurs open/high/low/close sont exprimées en prix si l'axe a été
    calibré par l'OCR, sinon en « prix pixel » (hauteur inversée).
    """

    index: int
    x: int
    open: float
    high: float
    low: float
    close: float
    bullish: bool

    @property
    def body(self) -> float:
        return abs(self.close - self.open)

    @property
    def range(self) -> float:
        return self.high - self.low

    @property
    def upper_wick(self) -> float:
        return self.high - max(self.open, self.close)

    @property
    def lower_wick(self) -> float:
        return min(self.open, self.close) - self.low


@dataclass(frozen=True)
class PatternMatch:
    name: str
    index: int  # index de la dernière bougie du motif
    direction: str  # "bullish" | "bearish" | "neutral"
    confidence: float


@dataclass(frozen=True)
class SwingPoint:
    """Extrémum local (pivot) confirmé par les bougies qui l'entourent."""

    index: int
    price: float
    kind: str  # "high" | "low"


@dataclass(frozen=True)
class TrendAssessment:
    """Lecture de la structure de marché : tendance, séquence de pivots, cassures."""

    direction: str  # "up" | "down" | "range"
    strength: float  # 0..1
    r2: float  # qualité de la régression des clôtures
    slope_per_candle: float
    swings: list[SwingPoint] = field(default_factory=list)
    sequence: list[str] = field(default_factory=list)  # HH, HL, LH, LL…
    events: list[str] = field(default_factory=list)  # BOS / CHoCH


@dataclass(frozen=True)
class Level:
    """Support ou résistance issu du regroupement de plusieurs pivots."""

    price: float
    kind: str  # "support" | "resistance"
    touches: int
    strength: float  # 0..1
    last_index: int


@dataclass(frozen=True)
class Trendline:
    """Droite de tendance ajustée sur les derniers pivots d'un même type."""

    kind: str  # "support" | "resistance"
    start_index: int
    end_index: int
    start_price: float
    end_price: float
    slope: float  # prix par bougie
    touches: int
    r2: float
    current: float  # valeur de la droite sur la dernière bougie
    status: str  # "active" | "broken"


@dataclass(frozen=True)
class IndicatorSnapshot:
    """Valeurs des indicateurs calculés à partir des bougies détectées."""

    last_close: float
    ema20: float | None = None
    ema50: float | None = None
    ema200: float | None = None
    rsi14: float | None = None
    macd: float | None = None
    macd_signal: float | None = None
    macd_hist: float | None = None
    atr14: float | None = None
    bb_upper: float | None = None
    bb_middle: float | None = None
    bb_lower: float | None = None
    bb_width_pct: float | None = None
    bias: int = 0  # -100..100
    notes: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ChartPattern:
    """Figure chartiste (double sommet, tête-épaules, triangle…)."""

    name: str
    category: str  # "reversal" | "continuation"
    direction: str  # "bullish" | "bearish" | "neutral"
    start_index: int
    end_index: int
    status: str  # "forming" | "confirmed"
    confidence: float
    neckline: float | None = None
    target: float | None = None


@dataclass(frozen=True)
class TradePlan:
    """Synthèse opérationnelle : biais, score, entrée, stop, objectifs, R:R."""

    bias: str  # "long" | "short" | "neutral"
    score: int  # -100..100
    strength: str  # "fort" | "modéré" | "faible"
    entry: float | None = None
    stop: float | None = None
    target1: float | None = None
    target2: float | None = None
    risk_reward: float | None = None
    risk_pct: float | None = None
    reasons: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class AnalysisResult:
    source: str
    candles: list[Candle] = field(default_factory=list)
    patterns: list[PatternMatch] = field(default_factory=list)
    texts: list[str] = field(default_factory=list)
    calibrated: bool = False
    profile: str = "default"
    symbol: str | None = None
    timeframe: str | None = None
    trend: TrendAssessment | None = None
    levels: list[Level] = field(default_factory=list)
    trendlines: list[Trendline] = field(default_factory=list)
    chart_patterns: list[ChartPattern] = field(default_factory=list)
    indicators: IndicatorSnapshot | None = None
    trade_plan: TradePlan | None = None
    score: int = 0
    bias: str = "neutral"

    def to_dict(self) -> dict:
        return asdict(self)
