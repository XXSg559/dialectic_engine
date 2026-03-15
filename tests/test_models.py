from models import RoundResult, AnalysisResult

def test_round_result_creation():
    r = RoundResult(round_num=1, output_a="a expanded", output_b="b expanded", parallax="the gap")
    assert r.round_num == 1
    assert r.parallax == "the gap"

def test_analysis_result_final_parallax():
    r = RoundResult(1, "a", "b", "gap1")
    result = AnalysisResult(event="test event", logic_a="logic a", logic_b="logic b", rounds=[r], converged_at=1)
    assert result.final_parallax == "gap1"

def test_analysis_result_no_rounds_raises():
    result = AnalysisResult(event="e", logic_a="a", logic_b="b", rounds=[], converged_at=None)
    try:
        _ = result.final_parallax
        assert False, "should raise"
    except IndexError:
        pass
