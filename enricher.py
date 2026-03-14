# enricher.py
from backends import SearchBackend, TavilyBackend

_ENRICH_PROMPT = """\
以下是关于"{keyword}"的搜索结果。请用2-4句话描述这个事件：发生了什么、涉及哪些主体、核心争议是什么。不要评价，只描述事实。

搜索结果：
{context}

如果搜索结果为空，直接把关键词作为事件描述返回。"""

async def enrich_event(keyword: str, backend: SearchBackend | None = None) -> str:
    """
    把关键词扩展成完整事件描述。
    无 backend 时用 TavilyBackend；搜索结果为空时直接返回 keyword。
    """
    if backend is None:
        backend = TavilyBackend()
    context = await backend.search(keyword)
    if not context:
        return keyword
    try:
        from agents import _make_client
        client = _make_client()
        response = await client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": _ENRICH_PROMPT.format(
                keyword=keyword, context=context[:2000]
            )}],
        )
        return response.choices[0].message.content.strip()
    except Exception:
        # LLM call failed — fall back to raw keyword so the pipeline can still run
        return keyword
