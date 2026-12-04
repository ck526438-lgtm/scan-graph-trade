import cv2

from scan_graph_trade.analyzer import analyze_image
from scan_graph_trade.cli import main
from scan_graph_trade.report import format_report


def test_report_contains_all_sections(synthetic_chart):
    result = analyze_image(synthetic_chart, use_ocr=False)
    text = format_report(result)
    for heading in (
        "RAPPORT D'ANALYSE",
        "STRUCTURE DE MARCHÉ",
        "NIVEAUX CLÉS",
        "INDICATEURS",
        "FIGURES CHARTISTES",
        "PLAN DE TRADE",
        "conseil en investissement",
    ):
        assert heading in text


def test_cli_analyze_smoke(tmp_path, synthetic_chart, capsys):
    image = tmp_path / "chart.png"
    assert cv2.imwrite(str(image), synthetic_chart)
    assert main(["analyze", str(image), "--no-ocr"]) == 0
    out = capsys.readouterr().out
    assert "RAPPORT D'ANALYSE" in out
    assert "PLAN DE TRADE" in out
