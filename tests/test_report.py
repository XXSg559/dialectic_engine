# tests/test_report.py
from models import RoundResult, AnalysisResult
from report import format_full, format_summary

def _make_result():
    rounds = [
        RoundResult(1, "output a round 1", "output b round 1", "parallax round 1"),
        RoundResult(2, "output a round 2", "output b round 2", "parallax round 2"),
    ]
    return AnalysisResult("test event", "logic a", "logic b", rounds, converged_at=2)

def test_full_report_contains_event():
    md = format_full(_make_result())
    assert "test event" in md

def test_full_report_contains_all_rounds():
    md = format_full(_make_result())
    assert "第 1 轮" in md
    assert "第 2 轮" in md
    assert "parallax round 1" in md
    assert "parallax round 2" in md

def test_full_report_contains_logics():
    md = format_full(_make_result())
    assert "logic a" in md
    assert "logic b" in md

def test_summary_contains_only_final_parallax():
    md = format_summary(_make_result())
    assert "parallax round 2" in md
    assert "parallax round 1" not in md

def test_summary_contains_event():
    md = format_summary(_make_result())
    assert "test event" in md
