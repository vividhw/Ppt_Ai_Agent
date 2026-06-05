from ddgs import DDGS

from src.search.base import BaseSearchEngine, SearchResult


class DuckDuckGoSearch(BaseSearchEngine):
    """Free web search using DuckDuckGo. No API key required."""

    def search(self, query: str, num_results: int = 5) -> list[SearchResult]:
        results = []
        try:
            with DDGS() as ddgs:
                for item in ddgs.text(query, max_results=num_results):
                    results.append(
                        SearchResult(
                            title=item.get("title", ""),
                            url=item.get("href", ""),
                            snippet=item.get("body", ""),
                        )
                    )
        except Exception:
            # DuckDuckGo may rate-limit; return empty on failure
            pass
        return results
