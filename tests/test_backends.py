import asyncio
from backends import MockBackend, SearchBackend

def test_mock_backend_returns_configured_string():
    backend = MockBackend("fake context")
    result = asyncio.run(backend.search("any query"))
    assert result == "fake context"

def test_mock_backend_default_is_empty():
    backend = MockBackend()
    result = asyncio.run(backend.search("any query"))
    assert result == ""

def test_mock_backend_is_search_backend():
    assert issubclass(MockBackend, SearchBackend)
