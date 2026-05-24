import asyncio
from datetime import UTC, datetime, timedelta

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


def test_month_window_selects_temporally_diverse_items_before_limit() -> None:
    as_of = datetime(2026, 5, 21, tzinfo=UTC)

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=[
                _raw_news_item(
                    item_id=index,
                    published_at=as_of - timedelta(days=index),
                    headline=f"Nvidia update day {index}",
                )
                for index in range(12)
            ],
        )

    adapter = FinnhubNewsAdapter(
        api_key="test-token",
        transport=httpx.MockTransport(handler),
    )
    request = NewsSearchRequest.recent_company_news(
        "What happened to Nvidia over the last month?",
        tickers=["NVDA"],
        as_of=as_of,
        days=30,
        limit=5,
    )

    response = asyncio.run(adapter.search(request))
    selected_dates = [item.published_at.date().isoformat() for item in response.items]

    assert len(response.items) == 5
    assert selected_dates[0] == "2026-05-21"
    assert selected_dates[-1] == "2026-05-10"
    assert all(
        item.metadata["selection_strategy"] == "temporal_diversity"
        for item in response.items
    )


def test_month_window_queries_bounded_subwindows_and_merges_older_items() -> None:
    as_of = datetime(2026, 5, 21, tzinfo=UTC)
    requested_windows: list[tuple[str, str]] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        from_date = request.url.params["from"]
        to_date = request.url.params["to"]
        requested_windows.append((from_date, to_date))
        published_at = datetime.fromisoformat(f"{from_date}T00:00:00+00:00")
        return httpx.Response(
            200,
            json=[
                _raw_news_item(
                    item_id=len(requested_windows),
                    published_at=published_at,
                    headline=f"Nvidia subwindow update {from_date}",
                )
            ],
        )

    adapter = FinnhubNewsAdapter(
        api_key="test-token",
        transport=httpx.MockTransport(handler),
    )
    request = NewsSearchRequest.recent_company_news(
        "What happened to Nvidia over the last month?",
        tickers=["NVDA"],
        as_of=as_of,
        days=30,
        limit=3,
    )

    response = asyncio.run(adapter.search(request))

    assert requested_windows == [
        ("2026-04-21", "2026-04-28"),
        ("2026-04-29", "2026-05-06"),
        ("2026-05-07", "2026-05-14"),
        ("2026-05-15", "2026-05-21"),
    ]
    assert [item.published_at.date().isoformat() for item in response.items] == [
        "2026-05-15",
        "2026-04-29",
        "2026-04-21",
    ]
    assert all(
        item.metadata["retrieval_strategy"] == "date_subwindows"
        for item in response.items
    )
    assert all(item.metadata["subwindow_count"] == 4 for item in response.items)
    assert all(
        item.metadata["selection_strategy"] == "temporal_diversity"
        for item in response.items
    )


def test_single_day_window_keeps_newest_items_by_limit() -> None:
    as_of = datetime(2026, 5, 21, tzinfo=UTC)
    requested_windows: list[tuple[str, str]] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        requested_windows.append(
            (request.url.params["from"], request.url.params["to"])
        )
        return httpx.Response(
            200,
            json=[
                _raw_news_item(
                    item_id=index,
                    published_at=as_of - timedelta(hours=index),
                    headline=f"Nvidia intraday update {index}",
                )
                for index in range(4)
            ],
        )

    adapter = FinnhubNewsAdapter(
        api_key="test-token",
        transport=httpx.MockTransport(handler),
    )
    request = NewsSearchRequest.recent_company_news(
        "Why did Nvidia move today?",
        tickers=["NVDA"],
        as_of=as_of,
        days=1,
        limit=2,
    )

    response = asyncio.run(adapter.search(request))

    assert [item.source_id for item in response.items] == [
        "finnhub-NVDA-0",
        "finnhub-NVDA-1",
    ]
    assert requested_windows == [("2026-05-20", "2026-05-21")]
    assert "selection_strategy" not in response.items[0].metadata


def test_multiple_tickers_are_queried_and_merged() -> None:
    requested_symbols: list[str] = []

    async def handler(request: httpx.Request) -> httpx.Response:
        symbol = request.url.params["symbol"]
        requested_symbols.append(symbol)
        return httpx.Response(
            200,
            json=[
                _raw_news_item(
                    item_id=len(requested_symbols),
                    published_at=datetime(2026, 5, 21, tzinfo=UTC),
                    headline=f"{symbol} renewable energy update",
                    ticker=symbol,
                )
            ],
        )

    adapter = FinnhubNewsAdapter(
        api_key="test-token",
        transport=httpx.MockTransport(handler),
    )
    request = NewsSearchRequest.recent_company_news(
        "renewable energy sector pressure financial news",
        tickers=["ENPH", "FSLR"],
        as_of=datetime(2026, 5, 21, tzinfo=UTC),
        days=30,
        limit=10,
    )

    response = asyncio.run(adapter.search(request))

    assert requested_symbols == ["ENPH", "FSLR"]
    assert [item.metadata["symbols"] for item in response.items] == [["ENPH"], ["FSLR"]]


def _raw_news_item(
    *,
    item_id: int,
    published_at: datetime,
    headline: str,
    ticker: str = "NVDA",
) -> dict[str, object]:
    return {
        "category": "company",
        "datetime": int(published_at.timestamp()),
        "headline": headline,
        "id": item_id,
        "image": "https://example.com/image.jpg",
        "related": ticker,
        "source": "Fixture Wire",
        "summary": f"{headline} with relevant company context.",
        "url": f"https://example.com/{ticker.lower()}-news-{item_id}",
    }
