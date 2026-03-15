import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from enricher import fetch_background


def test_fetch_background_returns_empty_when_search_empty():
    """If backend returns "", skip _denoise and return ""."""
    backend = MagicMock()
    backend.search = AsyncMock(return_value="")
    with patch("enricher._denoise", new=AsyncMock()) as mock_denoise:
        result = asyncio.run(fetch_background("some event", backend))
    assert result == ""
    mock_denoise.assert_not_called()


def test_fetch_background_calls_denoise_when_search_returns_content():
    """If backend returns content, pass it through _denoise."""
    backend = MagicMock()
    backend.search = AsyncMock(return_value="raw context")
    with patch("enricher._denoise", new=AsyncMock(return_value="denoised context")) as mock_denoise:
        result = asyncio.run(fetch_background("some event", backend))
    assert result == "denoised context"
    mock_denoise.assert_called_once_with("raw context")


def test_fetch_background_uses_tavily_when_no_backend():
    """Default backend is TavilyBackend."""
    with patch("enricher.TavilyBackend") as mock_tavily_cls:
        mock_instance = MagicMock()
        mock_instance.search = AsyncMock(return_value="")
        mock_tavily_cls.return_value = mock_instance
        asyncio.run(fetch_background("some event"))
    mock_tavily_cls.assert_called_once()


def test_denoise_calls_chat_with_correct_args():
    """_denoise calls _chat(client, DENOISE_SYSTEM, context)."""
    from enricher import _denoise
    mock_client = MagicMock()
    with patch("enricher._make_client", return_value=mock_client), \
         patch("enricher._chat", new=AsyncMock(return_value="denoised")) as mock_chat:
        result = asyncio.run(_denoise("raw text"))
    assert result == "denoised"
    from prompts import DENOISE_SYSTEM
    mock_chat.assert_called_once_with(mock_client, DENOISE_SYSTEM, "raw text")


def test_denoise_returns_raw_on_exception():
    """If _chat raises, _denoise falls back to returning the raw input."""
    from enricher import _denoise
    with patch("enricher._make_client", return_value=MagicMock()), \
         patch("enricher._chat", new=AsyncMock(side_effect=Exception("network error"))):
        result = asyncio.run(_denoise("raw text"))
    assert result == "raw text"
