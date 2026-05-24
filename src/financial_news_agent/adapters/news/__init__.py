"""News source adapters."""

from financial_news_agent.adapters.news.base import (
    NewsAdapter,
    NewsProviderCapabilities,
    NewsSearchRequest,
    NewsSearchResult,
    provider_supports_request,
)
from financial_news_agent.adapters.news.finnhub import FinnhubNewsAdapter
from financial_news_agent.adapters.news.fixture import FixtureNewsAdapter
from financial_news_agent.adapters.news.google_news_rss import GoogleNewsRssAdapter
from financial_news_agent.adapters.news.marketaux import MarketauxNewsAdapter
from financial_news_agent.adapters.news.multi import MultiSourceNewsAdapter

__all__ = [
    "FinnhubNewsAdapter",
    "FixtureNewsAdapter",
    "GoogleNewsRssAdapter",
    "MarketauxNewsAdapter",
    "MultiSourceNewsAdapter",
    "NewsAdapter",
    "NewsProviderCapabilities",
    "NewsSearchRequest",
    "NewsSearchResult",
    "provider_supports_request",
]
