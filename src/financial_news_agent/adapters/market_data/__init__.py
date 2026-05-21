"""Market-data adapters."""

from financial_news_agent.adapters.market_data.base import (
    MarketDataClient,
    MarketDataRequest,
    MarketDataResult,
)
from financial_news_agent.adapters.market_data.fixture import FixtureMarketDataClient

__all__ = [
    "FixtureMarketDataClient",
    "MarketDataClient",
    "MarketDataRequest",
    "MarketDataResult",
]
