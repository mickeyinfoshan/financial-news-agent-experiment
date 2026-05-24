import asyncio
import os
from datetime import UTC, datetime

import pytest

from financial_news_agent.adapters.news import MarketauxNewsAdapter, NewsSearchRequest


@pytest.mark.skipif(
    not os.getenv("MARKETAUX_API_KEY"),
    reason="MARKETAUX_API_KEY is not set; skipping live Marketaux news adapter smoke test.",
)
def test_live_marketaux_adapter_returns_source_items() -> None:
    adapter = MarketauxNewsAdapter(api_key=os.environ["MARKETAUX_API_KEY"])
    request = NewsSearchRequest.recent_company_news(
        "Meta financial news",
        tickers=[],
        as_of=datetime.now(UTC),
        days=30,
        limit=3,
    )

    response = asyncio.run(adapter.search(request))

    assert response.items or response.warnings
    assert all(item.provider == "marketaux" for item in response.items)
    assert all("api_token" not in (item.url or "") for item in response.items)
