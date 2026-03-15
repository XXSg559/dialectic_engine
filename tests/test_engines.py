import asyncio
from unittest.mock import AsyncMock, patch
from engines import AnalysisEngine, DialecticEngine, SingleAgentEngine
from models import AnalysisResult, RoundResult

def test_dialectic_engine_is_analysis_engine():
    assert issubclass(DialecticEngine, AnalysisEngine)

def test_single_agent_engine_is_analysis_engine():
    assert issubclass(SingleAgentEngine, AnalysisEngine)

def test_dialectic_engine_returns_analysis_result():
    mock_result = AnalysisResult("event", "a", "b", [RoundResult(1, "", "", "gap")], 1)
    # IMPORTANT: always mock run_dialectic — calling it directly replaces sys.stdout
    # via _Tee, which corrupts pytest's output capture.
    with patch("loop.run_dialectic", new=AsyncMock(return_value=mock_result)):
        engine = DialecticEngine()
        result = asyncio.run(engine.analyze("test event"))
    assert isinstance(result, AnalysisResult)
    assert result.event == "event"
