from abc import ABC, abstractmethod

class SearchBackend(ABC):
    @abstractmethod
    async def search(self, query: str) -> str:
        """Return context string for query, or '' if nothing found."""

class MockBackend(SearchBackend):
    def __init__(self, response: str = ""):
        self._response = response

    async def search(self, query: str) -> str:
        return self._response

class TavilyBackend(SearchBackend):
    """Wraps existing fetch_context logic from search.py."""
    async def search(self, query: str) -> str:
        from search import fetch_context
        return await fetch_context(query)

class PerplexityBackend(SearchBackend):
    """Placeholder — implement when Perplexity API key is available."""
    async def search(self, query: str) -> str:
        raise NotImplementedError("PerplexityBackend not yet implemented")
