"""News source adapters."""

from financial_news_agent.adapters.news.base import NewsAdapter, NewsSearchRequest
from financial_news_agent.adapters.news.fixture import FixtureNewsAdapter

__all__ = ["FixtureNewsAdapter", "NewsAdapter", "NewsSearchRequest"]
