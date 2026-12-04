import csv
import json

from scan_graph_trade.analyzer import analyze_image
from scan_graph_trade.export import export_csv, export_json
from scan_graph_trade.ocr.reader import fit_axis, parse_instrument


def test_exports(synthetic_chart, tmp_path):
    res = analyze_image(synthetic_chart, use_ocr=False)
    data = json.loads(export_json(res, tmp_path / "r.json").read_text())
    assert len(data["candles"]) == 2
    assert data["trend"]["direction"] in {"up", "down", "range"}
    assert isinstance(data["levels"], list)
    assert data["trade_plan"]["bias"] in {"long", "short", "neutral"}
    rows = list(csv.DictReader(export_csv(res, tmp_path / "r.csv").open()))
    assert "bullish_engulfing" in rows[1]["patterns"]


def test_fit_axis():
    calib = fit_axis([(0, 1.1000), (100, 1.0900), (200, 1.0800)])
    assert calib is not None and abs(calib(50) - 1.0950) < 1e-9
    assert fit_axis([(0, 1.0)]) is None


def test_parse_instrument():
    assert parse_instrument(["EURUSD,M5  O 1.08000 H 1.08100"]) == ("EURUSD", "M5")
    assert parse_instrument(["XAU/USD H1"]) == ("XAU/USD", "H1")
    assert parse_instrument(["aucun instrument ici"]) == (None, None)
