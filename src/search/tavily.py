from src.config import get_api_key
from src.search.base import BaseSearchEngine, SearchResult


class TavilySearch(BaseSearchEngine):
    """Paid web search using Tavily API. Higher quality, AI-optimized results."""

    def __init__(self, api_key: str | None = None):
        key = get_api_key("tavily", cli_value=api_key)
        try:
            from tavily import TavilyClient

            self._client = TavilyClient(api_key=key)
        except ImportError:
            raise ImportError(
                "Tavily client not installed. Run: pip install tavily-python"
            )

    def search(self, query: str, num_results: int = 5) -> list[SearchResult]:
        try:
            response = self._client.search(query, max_results=num_results)
        except Exception:
            return []

        results = []
        for item in response.get("results", []):
            results.append(
                SearchResult(
                    title=item.get("title", ""),
                    url=item.get("url", ""),
                    snippet=item.get("content", ""),
                )
            )
        return results
