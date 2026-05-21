import asyncio
from datetime import UTC, datetime

import httpx

from financial_news_agent.adapters.news import FinnhubNewsAdapter, NewsSearchRequest


def warning_codes(response) -> set[str]:
    return {warning.code for warning in response.warnings}


def test_missing_api_key_returns_structured_warning() -> None:
    adapter = FinnhubNewsAdapter(api_key=None)
    request = NewsSearchRequest.recent_company_news(
        "What happened to Nvidia over the last month?",
        tickers=["NVDA"],
        as_of=datetime(2026, 5, 21, tzinfo=UTC),
    )

    response = asyncio.run(adapter.search(request))

    assert response.items == []
    assert "news_provider_missing_api_key" in warning_codes(response)
    assert response.warnings[0].provider == "finnhub"


def test_quota_error_returns_warning_without_crashing() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v1/company-news"
        return httpx.Response(429, json={"error": "rate limit"})

    adapter = FinnhubNewsAdapter(
        api_key="test-token",
        max_attempts=1,
        transport=httpx.MockTransport(handler),
    )
    request = NewsSearchRequest.recent_company_news(
        "What happened to Nvidia over the last month?",
        tickers=["NVDA"],
        as_of=datetime(2026, 5, 21, tzinfo=UTC),
    )

    response = asyncio.run(adapter.search(request))

    assert response.items == []
    assert "news_provider_quota_error" in warning_codes(response)
    assert response.warnings[0].retryable is True


def test_success_response_normalizes_source_items() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["X-Finnhub-Token"] == "test-token"
        return httpx.Response(
            200,
            json=[
                {
                    "category": "company",
                    "datetime": 1779109200,
                    "headline": "Nvidia expands Blackwell supply",
                    "id": 123,
                    "image": "https://example.com/image.jpg",
                    "related": "NVDA",
                    "source": "Fixture Wire",
                    "summary": "Nvidia said supply should improve for cloud customers.",
                    "url": "https://example.com/nvidia-news",
                }
            ],
        )

    adapter = FinnhubNewsAdapter(
        api_key="test-token",
        transport=httpx.MockTransport(handler),
    )
    request = NewsSearchRequest.recent_company_news(
        "What happened to Nvidia over the last month?",
        tickers=["NVDA"],
        as_of=datetime(2026, 5, 21, tzinfo=UTC),
    )

    response = asyncio.run(adapter.search(request))

    assert response.warnings == []
    assert len(response.items) == 1
    assert response.items[0].provider == "finnhub"
    assert response.items[0].metadata["symbols"] == ["NVDA"]
