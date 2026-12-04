<p align="center">
  <img src="assets/logo/scan-graph-trade-logo.png" alt="Scan Graph Trade" width="520">
</p>

<h1 align="center">Scan Graph Trade</h1>

<p align="center">
  <b>Logiciel de trading intelligent qui scanne et analyse les captures d'écran de graphiques boursiers.</b><br>
  Chandeliers japonais · OCR · Structure de marché · Supports/résistances · Figures chartistes · Plan de trade
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-blue">
  <img alt="OpenCV" src="https://img.shields.io/badge/OpenCV-4.x-orange">
  <img alt="Licence" src="https://img.shields.io/badge/licence-MIT-green">
  <img alt="Statut" src="https://img.shields.io/badge/statut-v0.3-yellow">
</p>

---

## 📌 Présentation

**Scan Graph Trade** transforme une simple capture d'écran (TradingView, MetaTrader 4/5, cTrader, application mobile de broker…) en **analyse technique complète** :

1. il **détecte chaque chandelier** (ouverture, plus haut, plus bas, clôture) par vision par ordinateur ;
2. il **lit le texte** de l'image par OCR (symbole, unité de temps, graduations de l'axe des prix) pour convertir les pixels en **prix réels** ;
3. il **reconstruit la structure de marché** (pivots, HH/HL, cassures BOS/CHoCH) et repère **supports, résistances, canaux et figures chartistes** ;
4. il **calcule les indicateurs** (EMA, RSI, MACD, ATR, Bollinger) directement à partir des bougies détectées ;
5. il produit un **plan de trade chiffré** (biais, entrée, stop, objectifs, ratio risque/rendement) et **exporte** le tout en CSV ou JSON.

> ⚠️ Scan Graph Trade est un **outil d'aide à l'analyse**. Il ne constitue pas un conseil en investissement. Le trading comporte un risque élevé de perte en capital.

## ✨ Fonctionnalités

| Module | Description | Statut |
|---|---|---|
| 🕯️ **Détection des chandeliers** | Segmentation HSV (OpenCV), bougies pleines ou creuses, extraction OHLC | ✅ v0.1 |
| 🟢 **MetaTrader 5** | Profils Green On Black / Black On White / couleurs perso, détection automatique | ✅ v0.2 |
| 🔤 **OCR** | Lecture du texte (Tesseract), calibration de l'axe des prix et détection symbole/timeframe | ✅ v0.1 |
| 📐 **Figures en chandeliers** | Doji, marteau, étoile filante, avalement, harami, étoiles du matin/soir, trois soldats/corbeaux | ✅ v0.1 |
| 🏗️ **Structure de marché** | Pivots fractals, séquence HH/HL/LH/LL, tendance, cassures BOS et CHoCH | ✅ v0.3 |
| 📏 **Niveaux & canaux** | Supports/résistances par regroupement de touches, droites de tendance, canaux | ✅ v0.3 |
| 📊 **Figures chartistes** | Double sommet/creux, tête-épaules (et inversée), triangles, invalidation automatique | ✅ v0.3 |
| 📈 **Indicateurs** | EMA 20/50/200, RSI 14, MACD, ATR 14, bandes de Bollinger (calculés, sans dépendance) | ✅ v0.3 |
| 🎯 **Plan de trade** | Score global -100/+100, biais, entrée, stop structurel, objectifs, R:R, avertissements | ✅ v0.3 |
| 💾 **Export & rapport** | Rapport terminal complet, CSV (une ligne par bougie) et JSON détaillé | ✅ v0.3 |
| 🖼️ **Graphique annoté** | Overlay des niveaux, figures et pivots sur la capture | 🔜 |
| 🧠 **Modèle IA** | Classification des figures par apprentissage automatique | 🔜 |
| 🖥️ **Interface** | Application web / bureau avec glisser-déposer des captures | 🔜 |

## 🗂️ Structure du projet

```
scan-graph-trade/
├── src/scan_graph_trade/
│   ├── analyzer.py          # Pipeline complet image → résultat
│   ├── cli.py               # Commande `sgt`
│   ├── report.py            # Rapport d'analyse texte
│   ├── labels.py            # Libellés français
│   ├── models.py            # Candle, PatternMatch, Level, Trendline, TradePlan…
│   ├── detection/           # Détection des chandeliers (OpenCV)
│   ├── ocr/                 # OCR + calibration de l'axe des prix
│   ├── patterns/            # Figures en chandeliers
│   ├── analysis/            # Structure, niveaux, trendlines, indicateurs, figures, plan
│   └── export/              # Export CSV / JSON
├── tests/                   # Tests unitaires (pytest, graphiques synthétiques)
├── docs/                    # Architecture, roadmap
├── assets/
│   ├── logo/                # Logo et icône
│   └── samples/             # Captures d'exemple
├── pyproject.toml
├── requirements.txt
└── requirements-dev.txt
```

## 🚀 Installation

### Prérequis

- **Python 3.10+**
- **Tesseract OCR** (facultatif mais recommandé, pour convertir les pixels en prix) :

| Système | Commande |
|---|---|
| Windows | Installer depuis [UB-Mannheim/tesseract](https://github.com/UB-Mannheim/tesseract/wiki) puis ajouter au `PATH` |
| Ubuntu / Debian / Kali | `sudo apt install tesseract-ocr` |
| macOS | `brew install tesseract` |
| Termux (Android) | `pkg install tesseract` |

### Installation du projet

```bash
git clone https://github.com/ck526438-lgtm/scan-graph-trade.git
cd scan-graph-trade

python -m venv .venv
# Windows : .venv\Scripts\activate
source .venv/bin/activate

pip install -e ".[dev]"
```

Ou, sans installation en mode paquet : `pip install -r requirements.txt`.

## 🧪 Utilisation

### En ligne de commande

```bash
sgt analyze assets/samples/capture.png --json resultat.json --csv bougies.csv
```

Exemple de sortie (extrait) :

```
SCAN GRAPH TRADE — RAPPORT D'ANALYSE
==================================================================
Source          : assets/samples/capture.png
Profil          : mt5_green_on_black
Instrument      : EURUSD · M5
Bougies         : 332 · axe des prix calibré : oui
Biais global    : ACHAT · score +38/100 · force modérée

STRUCTURE DE MARCHÉ
------------------------------------------------------------------
Tendance        : haussière · force 68% · R² 0.71
Séquence        : HH, HL, HH, HL
Cassures        : BOS haussier : cassure de 1.09750 (bougie #312)

NIVEAUX CLÉS (les plus proches)
------------------------------------------------------------------
Résistance       1.09850   3 touche(s)   force 82%
Support          1.09420   4 touche(s)   force 91%

FIGURES CHARTISTES
------------------------------------------------------------------
Double creux             haussier  confirmée     confiance 78% · col 1.09420 · objectif 1.09780

PLAN DE TRADE
------------------------------------------------------------------
Biais           : ACHAT · force modéré · score +38/100
Entrée          : 1.09640
Stop            : 1.09310   (risque 0.30 %)
Objectif 1      : 1.09990
Ratio R:R       : 1.20
```

Le rapport inclut aussi les droites de tendance, le tableau de bord des indicateurs
(EMA, RSI, MACD, ATR, Bollinger) et les figures en chandeliers récentes.

Options : `--profile` pour forcer un schéma de couleurs, `--no-ocr` pour désactiver Tesseract (les valeurs restent alors en coordonnées pixel), `--last N` pour limiter les figures en chandeliers affichées.

### En Python

```python
from scan_graph_trade.analyzer import analyze_file
from scan_graph_trade.export import export_csv

result = analyze_file("capture.png")

print(result.symbol, result.timeframe)        # EURUSD M5 (si OCR)
print(result.trend.direction, result.score)   # up 38
print(result.trade_plan.bias, result.trade_plan.risk_reward)

for level in result.levels:
    print(level.kind, level.price, level.touches)

for pattern in result.chart_patterns:
    print(pattern.name, pattern.status, pattern.confidence)

export_csv(result, "bougies.csv")
```

### 🟢 MetaTrader 5

Scan Graph Trade est optimisé pour les captures **MT5** (Fichier > Enregistrer sous image, ou capture d'écran classique). Le schéma de couleurs est **détecté automatiquement** :

| Schéma MT5 (clic droit > Propriétés > Couleurs) | Profil | Comment les bougies sont reconnues |
|---|---|---|
| **Green On Black** (défaut) | `mt5_green_on_black` | Contour vert ; haussière **creuse**, baissière **pleine blanche** |
| **Black On White** | `mt5_black_on_white` | Contour noir ; haussière **blanche**, baissière **noire** |
| Couleurs perso vert / rouge | `mt5_colored` | Couleur du corps |

```bash
sgt analyze capture_mt5.png                        # détection automatique
sgt analyze capture_mt5.png --profile mt5_green_on_black
```

Le logiciel ignore automatiquement l'en-tête (symbole, unité de temps), l'axe des prix, l'axe du temps, la grille et la ligne Bid. Il résiste aux captures compressées en JPEG (WhatsApp, Telegram).

**Conseils pour de meilleurs résultats :**
- capturez en **PNG** si possible et zoomez pour que les bougies fassent au moins 5 px de large ;
- masquez les indicateurs de même couleur que les bougies (ou analysez une capture sans indicateurs) ;
- gardez l'axe des prix visible : l'OCR s'en sert pour convertir les pixels en prix réels.

### Adapter les couleurs à votre plateforme

```python
from scan_graph_trade.detection import DetectorConfig
from scan_graph_trade.analyzer import analyze_file

config = DetectorConfig(
    bull_ranges=[((35, 60, 60), (100, 255, 255))],                          # vert
    bear_ranges=[((0, 80, 80), (25, 255, 255)), ((165, 80, 80), (179, 255, 255))],  # rouge
)
result = analyze_file("capture.png", config=config)
```

## ✅ Tests

```bash
pytest            # tests unitaires
pytest --cov      # avec couverture
ruff check src    # qualité du code
```

## 🛣️ Feuille de route

Voir [`docs/ROADMAP.md`](docs/ROADMAP.md) et [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## 🤝 Contribuer

1. Forkez le dépôt
2. Créez une branche : `git checkout -b feature/ma-fonctionnalite`
3. Commitez : `git commit -m "feat: ajoute ..."`
4. Poussez et ouvrez une Pull Request

## 📄 Licence

Distribué sous licence **MIT** — voir [`LICENSE`](LICENSE).

---

<p align="center">Développé par <b>Christ</b> · <a href="https://github.com/ck526438-lgtm">@ck526438-lgtm</a></p>
