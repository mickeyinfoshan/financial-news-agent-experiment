from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.adapters.news import (
    FinnhubNewsAdapter,
    FixtureNewsAdapter,
    NewsProviderCapabilities,
    NewsSearchRequest,
    provider_supports_request,
)

FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "news" / "nvidia_recent.json"
AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def test_finnhub_capabilities_are_ticker_only() -> None:
    capabilities = FinnhubNewsAdapter(api_key="test-token").capabilities

    assert capabilities.provider == "finnhub"
    assert capabilities.supports_ticker_news is True
    assert capabilities.supports_keyword_search is False
    assert capabilities.supports_industry_query is False
    assert capabilities.uses_query_text is False
    assert capabilities.requires_api_key is True


def test_fixture_capabilities_support_keyword_and_industry_queries() -> None:
    capabilities = FixtureNewsAdapter(FIXTURE_PATH).capabilities

    assert capabilities.provider == "fixture"
    assert capabilities.supports_ticker_news is True
    assert capabilities.supports_keyword_search is True
    assert capabilities.supports_industry_query is True
    assert capabilities.uses_query_text is True
    assert capabilities.requires_api_key is False


def test_provider_supports_request_rejects_no_ticker_for_finnhub() -> None:
    request = NewsSearchRequest.recent_company_news(
        "recent baijiu sector financial news",
        tickers=[],
        as_of=AS_OF,
    )

    capabilities = FinnhubNewsAdapter(api_key="test-token").capabilities

    assert provider_supports_request(capabilities, request) is False


def test_provider_supports_request_allows_ticker_for_finnhub() -> None:
    request = NewsSearchRequest.recent_company_news(
        "What happened to Meta over the last month?",
        tickers=["META"],
        as_of=AS_OF,
    )

    capabilities = FinnhubNewsAdapter(api_key="test-token").capabilities

    assert provider_supports_request(capabilities, request) is True


def test_provider_supports_request_allows_keyword_capable_provider_without_ticker() -> None:
    capabilities = NewsProviderCapabilities(
        provider="keyword-news",
        supports_keyword_search=True,
        supports_industry_query=True,
        uses_query_text=True,
        requires_api_key=True,
    )
    request = NewsSearchRequest.recent_company_news(
        "recent baijiu sector financial news",
        tickers=[],
        as_of=AS_OF,
    )

    assert provider_supports_request(capabilities, request) is True
