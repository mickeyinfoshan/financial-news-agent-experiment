import asyncio
import os
from datetime import UTC, datetime

import pytest

from financial_news_agent.adapters.news import FinnhubNewsAdapter, NewsSearchRequest


@pytest.mark.skipif(
    not os.getenv("FINNHUB_API_KEY"),
    reason="FINNHUB_API_KEY is not set; skipping live Finnhub company-news test.",
)
def test_live_finnhub_company_news_returns_normalized_items() -> None:
    adapter = FinnhubNewsAdapter(api_key=os.environ["FINNHUB_API_KEY"])
    request = NewsSearchRequest.recent_company_news(
        "What happened to Nvidia over the last month?",
        tickers=["NVDA"],
        as_of=datetime.now(UTC),
        days=30,
        limit=5,
    )

    response = asyncio.run(adapter.search(request))

    assert response.items
    assert all(item.provider == "finnhub" for item in response.items)
    assert all(item.excerpt for item in response.items)
