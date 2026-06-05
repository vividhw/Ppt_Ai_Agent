from src.search.base import BaseSearchEngine, SearchResult
from src.search.duckduckgo import DuckDuckGoSearch
from src.search.tavily import TavilySearch


def create_search_engine(name: str) -> BaseSearchEngine:
    """Factory function: create a search engine instance by name.

    Args:
        name: 'duckduckgo' or 'tavily'
    """
    engines = {
        "duckduckgo": DuckDuckGoSearch,
        "tavily": TavilySearch,
    }
    cls = engines.get(name)
    if not cls:
        raise ValueError(
            f"Unknown search engine: {name}. " f"Choose from: {', '.join(engines)}"
        )
    return cls()
