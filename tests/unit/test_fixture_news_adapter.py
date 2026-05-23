import asyncio
from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.adapters.news import FixtureNewsAdapter, NewsSearchRequest

FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "news" / "nvidia_recent.json"
RENEWABLE_FIXTURE_PATH = (
    Path(__file__).parents[1] / "fixtures" / "news" / "renewable_energy_recent.json"
)


def test_fixture_adapter_returns_at_least_five_nvidia_items() -> None:
    adapter = FixtureNewsAdapter(FIXTURE_PATH)
    request = NewsSearchRequest.recent_company_news(
        "What happened to Nvidia over the last month?",
        tickers=["NVDA"],
        as_of=datetime(2026, 5, 21, tzinfo=UTC),
        days=30,
        limit=10,
    )

    response = asyncio.run(adapter.search(request))
    items = response.items

    assert len(items) >= 5
    assert response.warnings == []
    assert all(item.provider == "fixture-news" for item in items)
    assert all("NVDA" in item.metadata["symbols"] for item in items)


def test_fixture_adapter_applies_limit_and_date_window() -> None:
    adapter = FixtureNewsAdapter(FIXTURE_PATH)
    request = NewsSearchRequest(
        query="Nvidia",
        tickers=["NVDA"],
        start_datetime=datetime(2026, 5, 1, tzinfo=UTC),
        end_datetime=datetime(2026, 5, 21, tzinfo=UTC),
        limit=2,
    )

    response = asyncio.run(adapter.search(request))
    items = response.items

    assert len(items) == 2
    assert items[0].published_at >= items[1].published_at


def test_fixture_adapter_matches_industry_query_without_ticker() -> None:
    adapter = FixtureNewsAdapter(RENEWABLE_FIXTURE_PATH)
    request = NewsSearchRequest.recent_company_news(
        "renewable energy sector pressure financial news",
        tickers=[],
        as_of=datetime(2026, 5, 21, tzinfo=UTC),
        days=30,
        limit=10,
    )

    response = asyncio.run(adapter.search(request))
    items = response.items

    assert len(items) >= 3
    assert all(item.metadata["symbols"] == [] for item in items)
