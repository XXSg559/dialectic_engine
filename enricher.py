# enricher.py
from agents import _make_client, _chat
from backends import SearchBackend, TavilyBackend
from prompts import DENOISE_SYSTEM


async def _denoise(context: str) -> str:
    """Strip interpretive framing from raw context. Falls back to raw on error."""
    client = _make_client()
    try:
        return await _chat(client, DENOISE_SYSTEM, context)
    except Exception:
        return context


async def fetch_background(keyword: str, backend: SearchBackend | None = None) -> str:
    """
    搜索关键词，返回去噪后的背景文本。
    无 backend 时用 TavilyBackend；搜索失败或无结果时返回 ""。
    """
    if backend is None:
        backend = TavilyBackend()
    raw = await backend.search(keyword)
    if not raw:
        return ""
    return await _denoise(raw)
