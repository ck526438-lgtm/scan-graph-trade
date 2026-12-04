# Architecture

```
 Capture d'écran (PNG/JPG)
          │
          ▼
 ┌─────────────────┐     ┌──────────────────────────┐
 │  OCR (Tesseract)│────▶│ Calibration axe des prix │  prix = a·y + b
 │  symbole / TF   │     └────────────┬─────────────┘
 └─────────────────┘                  │
          │                           ▼
          ▼             ┌─────────────────────────────────┐
 ┌─────────────────┐    │ Détection des chandeliers       │ → Candle(OHLC)
 │  Métadonnées    │    │ (OpenCV, masques HSV)           │
 └─────────────────┘    └────────────────┬────────────────┘
                                        ▼
                 ┌──────────────────────────────────────────────┐
                 │ Analyse technique (package `analysis`)       │
                 │                                              │
                 │  structure.py    pivots, HH/HL, BOS/CHoCH    │ → TrendAssessment
                 │  levels.py       supports / résistances      │ → Level[]
                 │  trendlines.py   droites et canaux           │ → Trendline[]
                 │  indicators.py   EMA, RSI, MACD, ATR, BB     │ → IndicatorSnapshot
                 │  chart_patterns  doubles, tête-épaules…      │ → ChartPattern[]
                 │  trade_plan.py   score + entrée/stop/cibles  │ → TradePlan
                 └───────────────────────┬──────────────────────┘
                                         ▼
                        Rapport terminal · Export CSV / JSON
```

## Modules

- **`detection/candles.py`** — masques HSV haussier/baissier, regroupement des colonnes en bougies, mèche → high/low, zone la plus large → corps.
- **`detection/profiles.py`** — profils de couleurs (MT5, perso) et détection automatique du thème.
- **`ocr/reader.py`** — lecture des graduations de la bande droite, régression linéaire pixel→prix (pente négative obligatoire), extraction symbole/timeframe.
- **`patterns/candlestick.py`** — règles classiques sur 1, 2 et 3 bougies, avec niveau de confiance.
- **`analysis/structure.py`** — pivots fractals, séquence HH/HL/LH/LL (8 derniers labels), régression des clôtures (pente, R²), cassures BOS/CHoCH.
- **`analysis/levels.py`** — regroupement des pivots par proximité (tolérance liée à l'ATR), force = touches × fraîcheur ; seuls les niveaux testés au moins deux fois sont retenus.
- **`analysis/trendlines.py`** — ajustement sur les 6 derniers creux/sommets, fenêtre réduite (6→3) si le R² est insuffisant, statut active/cassée.
- **`analysis/indicators.py`** — EMA 20/50/200, RSI 14 (Wilder), MACD 12/26/9, ATR 14, Bollinger 20/2 ; biais composite -100..+100.
- **`analysis/chart_patterns.py`** — double sommet/creux, tête-épaules et inverse, triangles ; invalidation si le prix retraverse la ligne de cou ou dépasse l'extrême de la figure.
- **`analysis/trade_plan.py`** — score pondéré (structure 35 %, indicateurs 30 %, figures chartistes 20 %, chandeliers 15 %), stop sur le dernier pivot ± 0,25 ATR, objectifs sur les niveaux, R:R et avertissements.
- **`report.py`** — mise en forme du rapport terminal ; **`export/`** sérialise CSV/JSON.

## Choix techniques

- **Aucune dépendance d'analyse supplémentaire** : indicateurs et statistiques sont implémentés en NumPy, le pipeline reste léger et testable hors ligne.
- **Unités relatives** : toutes les tolérances (niveaux, figures, stop) sont exprimées en fractions d'ATR, ce qui rend l'analyse indépendante du zoom et de la calibration.
- **Robustesse aux faux positifs** : un niveau exige deux touches, une figure chartiste est invalidée si le prix repasse de l'autre côté, les figures qui se chevauchent dans le même sens sont dédupliquées.

## Limites connues

- Les bougies doivent être colorées ou suivre un profil MT5 reconnu (pas de thème exotique arbitraire).
- Les indicateurs superposés de la même couleur que les bougies peuvent créer du bruit.
- La calibration OCR suppose une échelle de prix linéaire ; sans Tesseract, les niveaux restent en pixels.
- Les figures chartistes sont détectées par règles géométriques : elles indiquent une **structure probable**, pas une certitude.
