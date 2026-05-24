import asyncio
from datetime import UTC, datetime, timedelta

from financial_news_agent.adapters.news import (
    MultiSourceNewsAdapter,
    NewsProviderCapabilities,
    NewsSearchRequest,
    NewsSearchResult,
)
from financial_news_agent.models import RunWarning, SourceItem, SourceType

AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


class FakeNewsAdapter:
    def __init__(
        self,
        capabilities: NewsProviderCapabilities,
        result: NewsSearchResult,
    ) -> None:
        self.capabilities = capabilities
        self.result = result
        self.requests: list[NewsSearchRequest] = []

    async def search(self, request: NewsSearchRequest) -> NewsSearchResult:
        self.requests.append(request)
        return self.result


def test_multi_source_skips_ticker_only_provider_for_no_ticker_request() -> None:
    finnhub = FakeNewsAdapter(_finnhub_capabilities(), NewsSearchResult())
    marketaux = FakeNewsAdapter(
        _marketaux_capabilities(),
        NewsSearchResult(items=[source("marketaux-baijiu", provider="marketaux")]),
    )
    google_news = FakeNewsAdapter(
        _google_news_capabilities(),
        NewsSearchResult(items=[source("google-baijiu", provider="google_news_rss")]),
    )
    adapter = MultiSourceNewsAdapter([finnhub, marketaux, google_news])
    request = NewsSearchRequest.recent_company_news(
        "recent baijiu sector financial news",
        tickers=[],
        as_of=AS_OF,
    )

    response = asyncio.run(adapter.search(request))

    assert finnhub.requests == []
    assert len(marketaux.requests) == 1
    assert len(google_news.requests) == 1
    assert [item.provider for item in response.items] == [
        "marketaux",
        "google_news_rss",
    ]
    assert response.warnings == []


def test_multi_source_preserves_success_when_other_provider_warns() -> None:
    finnhub = FakeNewsAdapter(
        _finnhub_capabilities(),
        NewsSearchResult(items=[source("finnhub-meta", provider="finnhub")]),
    )
    marketaux = FakeNewsAdapter(
        _marketaux_capabilities(),
        NewsSearchResult(
            warnings=[
                RunWarning(
                    code="news_provider_quota_error",
                    message="Marketaux quota reached.",
                    provider="marketaux",
                    retryable=True,
                )
            ]
        ),
    )
    adapter = MultiSourceNewsAdapter([finnhub, marketaux])
    request = NewsSearchRequest.recent_company_news(
        "What happened to Meta over the last month?",
        tickers=["META"],
        as_of=AS_OF,
    )

    response = asyncio.run(adapter.search(request))

    assert [item.provider for item in response.items] == ["finnhub"]
    assert {warning.code for warning in response.warnings} == {"news_provider_quota_error"}


def test_multi_source_deduplicates_by_url_and_sorts_by_published_date() -> None:
    older = source(
        "marketaux-meta",
        provider="marketaux",
        url="https://example.com/same-story",
        published_at=AS_OF - timedelta(days=2),
    )
    newer = source(
        "finnhub-meta",
        provider="finnhub",
        url="https://example.com/same-story",
        published_at=AS_OF - timedelta(days=1),
    )
    newest = source(
        "marketaux-meta-2",
        provider="marketaux",
        url="https://example.com/other-story",
        published_at=AS_OF,
    )
    adapter = MultiSourceNewsAdapter(
        [
            FakeNewsAdapter(_finnhub_capabilities(), NewsSearchResult(items=[newer])),
            FakeNewsAdapter(
                _marketaux_capabilities(),
                NewsSearchResult(items=[older, newest]),
            ),
        ]
    )
    request = NewsSearchRequest.recent_company_news(
        "What happened to Meta over the last month?",
        tickers=["META"],
        as_of=AS_OF,
    )

    response = asyncio.run(adapter.search(request))

    assert [item.source_id for item in response.items] == [
        "marketaux-meta-2",
        "finnhub-meta",
    ]


def test_multi_source_reports_query_usable_providers() -> None:
    adapter = MultiSourceNewsAdapter(
        [
            FakeNewsAdapter(_finnhub_capabilities(), NewsSearchResult()),
            FakeNewsAdapter(_marketaux_capabilities(), NewsSearchResult()),
            FakeNewsAdapter(_google_news_capabilities(), NewsSearchResult()),
        ]
    )
    request = NewsSearchRequest.recent_company_news(
        "What happened to Meta over the last month?",
        tickers=["META"],
        as_of=AS_OF,
    )

    assert adapter.supported_providers(request) == [
        "finnhub",
        "marketaux",
        "google_news_rss",
    ]
    assert adapter.query_usable_providers(request) == [
        "marketaux",
        "google_news_rss",
    ]


def test_multi_source_keeps_industry_query_clean_for_query_providers() -> None:
    finnhub = FakeNewsAdapter(_finnhub_capabilities(), NewsSearchResult())
    google_news = FakeNewsAdapter(_google_news_capabilities(), NewsSearchResult())
    adapter = MultiSourceNewsAdapter([finnhub, google_news])
    request = NewsSearchRequest.recent_company_news(
        "renewable energy sector pressure financial news solar demand",
        tickers=["ENPH", "FSLR", "SEDG"],
        as_of=AS_OF,
    )

    asyncio.run(adapter.search(request))

    assert finnhub.requests[0].tickers == ["ENPH", "FSLR", "SEDG"]
    assert google_news.requests[0].tickers == []
    assert google_news.requests[0].query == request.query


def _finnhub_capabilities() -> NewsProviderCapabilities:
    return NewsProviderCapabilities(
        provider="finnhub",
        supports_ticker_news=True,
        uses_query_text=False,
        requires_api_key=True,
    )


def _marketaux_capabilities() -> NewsProviderCapabilities:
    return NewsProviderCapabilities(
        provider="marketaux",
        supports_ticker_news=True,
        supports_keyword_search=True,
        supports_industry_query=True,
        uses_query_text=True,
        requires_api_key=True,
    )


def _google_news_capabilities() -> NewsProviderCapabilities:
    return NewsProviderCapabilities(
        provider="google_news_rss",
        supports_ticker_news=True,
        supports_keyword_search=True,
        supports_industry_query=True,
        uses_query_text=True,
        requires_api_key=False,
    )


def source(
    source_id: str,
    *,
    provider: str,
    url: str | None = None,
    published_at: datetime = AS_OF,
) -> SourceItem:
    return SourceItem(
        source_id=source_id,
        source_type=SourceType.NEWS,
        provider=provider,
        title=f"{provider} article",
        url=url or f"https://example.com/{source_id}",
        published_at=published_at,
        retrieved_at=AS_OF,
        excerpt=f"{provider} article about Meta.",
        raw_payload={"id": source_id},
        metadata={"symbols": ["META"]},
    )
