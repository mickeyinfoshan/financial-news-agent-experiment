"""News source adapters."""

from financial_news_agent.adapters.news.base import (
    NewsAdapter,
    NewsSearchRequest,
    NewsSearchResult,
)
from financial_news_agent.adapters.news.finnhub import FinnhubNewsAdapter
from financial_news_agent.adapters.news.fixture import FixtureNewsAdapter

__all__ = [
    "FinnhubNewsAdapter",
    "FixtureNewsAdapter",
    "NewsAdapter",
    "NewsSearchRequest",
    "NewsSearchResult",
]
