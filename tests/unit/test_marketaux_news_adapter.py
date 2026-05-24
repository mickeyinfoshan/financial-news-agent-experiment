import asyncio
from datetime import UTC, datetime

import httpx

from financial_news_agent.adapters.news import MarketauxNewsAdapter, NewsSearchRequest

AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def warning_codes(response) -> set[str]:
    return {warning.code for warning in response.warnings}


def test_missing_api_key_returns_structured_warning() -> None:
    adapter = MarketauxNewsAdapter(api_key=None)
    request = NewsSearchRequest.recent_company_news(
        "What happened to Meta over the last month?",
        tickers=["META"],
        as_of=AS_OF,
    )

    response = asyncio.run(adapter.search(request))

    assert response.items == []
    assert "news_provider_missing_api_key" in warning_codes(response)
    assert response.warnings[0].provider == "marketaux"


def test_quota_error_returns_warning_without_crashing() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/news/all"
        return httpx.Response(429, json={"error": {"code": "usage_limit_reached"}})

    adapter = MarketauxNewsAdapter(
        api_key="test-token",
        max_attempts=1,
        transport=httpx.MockTransport(handler),
    )
    request = NewsSearchRequest.recent_company_news(
        "What happened to Meta over the last month?",
        tickers=["META"],
        as_of=AS_OF,
    )

    response = asyncio.run(adapter.search(request))

    assert response.items == []
    assert "news_provider_quota_error" in warning_codes(response)
    assert response.warnings[0].retryable is True


def test_auth_error_returns_warning_without_crashing() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/news/all"
        return httpx.Response(401, json={"error": {"code": "invalid_api_token"}})

    adapter = MarketauxNewsAdapter(
        api_key="bad-token",
        max_attempts=1,
        transport=httpx.MockTransport(handler),
    )
    request = NewsSearchRequest.recent_company_news(
        "What happened to Meta over the last month?",
        tickers=["META"],
        as_of=AS_OF,
    )

    response = asyncio.run(adapter.search(request))

    assert response.items == []
    assert "news_provider_auth_error" in warning_codes(response)
    assert response.warnings[0].retryable is False


def test_keyword_request_normalizes_source_items() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        params = dict(request.url.params)
        assert request.url.path == "/v1/news/all"
        assert params["api_token"] == "test-token"
        assert params["search"] == "recent baijiu sector financial news"
        assert "symbols" not in params
        assert params["limit"] == "3"
        assert params["published_after"] == "2026-04-21T00:00"
        assert params["published_before"] == "2026-05-21T00:00"
        return httpx.Response(
            200,
            json={
                "meta": {"found": 1, "returned": 1, "limit": 3, "page": 1},
                "data": [
                    {
                        "uuid": "article-1",
                        "title": "Baijiu shares fall as demand worries deepen",
                        "description": "Chinese liquor makers faced demand concerns.",
                        "keywords": "baijiu, China, consumer",
                        "snippet": "Baijiu companies fell after reports of weaker banquet demand.",
                        "url": "https://example.com/baijiu",
                        "language": "en",
                        "published_at": "2026-05-20T12:30:00.000000Z",
                        "source": "example.com",
                        "relevance_score": 12.5,
                        "entities": [
                            {
                                "symbol": "600519.SS",
                                "name": "Kweichow Moutai",
                                "country": "cn",
                                "industry": "Consumer Defensive",
                            }
                        ],
                    }
                ],
            },
        )

    adapter = MarketauxNewsAdapter(
        api_key="test-token",
        transport=httpx.MockTransport(handler),
    )
    request = NewsSearchRequest(
        query="recent baijiu sector financial news",
        tickers=[],
        start_datetime=datetime(2026, 4, 21, tzinfo=UTC),
        end_datetime=AS_OF,
        limit=10,
    )

    response = asyncio.run(adapter.search(request))

    assert response.warnings == []
    assert len(response.items) == 1
    item = response.items[0]
    assert item.source_id == "marketaux-article-1"
    assert item.provider == "marketaux"
    assert item.title == "Baijiu shares fall as demand worries deepen"
    assert item.excerpt == "Baijiu companies fell after reports of weaker banquet demand."
    assert item.published_at == datetime(2026, 5, 20, 12, 30, tzinfo=UTC)
    assert item.metadata["symbols"] == ["600519.SS"]
    assert item.metadata["industries"] == ["Consumer Defensive"]
    assert item.metadata["countries"] == ["cn"]


def test_ticker_request_sends_symbols_and_entity_filters() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        params = dict(request.url.params)
        assert params["symbols"] == "META"
        assert params["filter_entities"] == "true"
        assert params["must_have_entities"] == "true"
        return httpx.Response(
            200,
            json={
                "meta": {"found": 0, "returned": 0, "limit": 3, "page": 1},
                "data": [],
            },
        )

    adapter = MarketauxNewsAdapter(
        api_key="test-token",
        transport=httpx.MockTransport(handler),
    )
    request = NewsSearchRequest.recent_company_news(
        "What happened to Meta over the last month?",
        tickers=["META"],
        as_of=AS_OF,
    )

    response = asyncio.run(adapter.search(request))

    assert response.items == []
    assert "news_provider_empty_results" in warning_codes(response)


def test_unexpected_payload_returns_warning() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"meta": {"found": 1}})

    adapter = MarketauxNewsAdapter(
        api_key="test-token",
        transport=httpx.MockTransport(handler),
    )
    request = NewsSearchRequest.recent_company_news(
        "What happened to Meta over the last month?",
        tickers=["META"],
        as_of=AS_OF,
    )

    response = asyncio.run(adapter.search(request))

    assert response.items == []
    assert "news_provider_unexpected_payload" in warning_codes(response)
