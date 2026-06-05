from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class SearchResult:
    """A single search result from any search engine."""

    title: str
    url: str
    snippet: str


class BaseSearchEngine(ABC):
    """Abstract base class for all search engines."""

    @abstractmethod
    def search(self, query: str, num_results: int = 5) -> list[SearchResult]:
        """Execute a search and return a list of results."""
        ...
