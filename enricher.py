# enricher.py
from backends import SearchBackend, TavilyBackend


async def fetch_background(keyword: str, backend: SearchBackend | None = None) -> str:
    """
    搜索关键词，返回原始背景文本。
    无 backend 时用 TavilyBackend；搜索失败或无结果时返回 ""。
    """
    if backend is None:
        backend = TavilyBackend()
    return await backend.search(keyword)
