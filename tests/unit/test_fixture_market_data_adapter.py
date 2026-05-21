import asyncio
from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.adapters.market_data import FixtureMarketDataClient, MarketDataRequest
from financial_news_agent.models import SourceType

FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "market_data" / "nvidia_recent.json"


def test_fixture_market_data_returns_price_volume_context() -> None:
    client = FixtureMarketDataClient(FIXTURE_PATH)
    request = MarketDataRequest(
        ticker="NVDA",
        start_datetime=datetime(2026, 4, 21, tzinfo=UTC),
        end_datetime=datetime(2026, 5, 21, tzinfo=UTC),
    )

    response = asyncio.run(client.snapshot(request))

    assert response.warnings == []
    assert len(response.items) == 1
    assert response.items[0].source_type == SourceType.MARKET_DATA
    assert "average daily volume" in response.items[0].excerpt
    assert response.items[0].metadata["return_percent"] == 13.7


def test_fixture_market_data_empty_result_returns_warning() -> None:
    client = FixtureMarketDataClient(FIXTURE_PATH)
    request = MarketDataRequest(
        ticker="TSLA",
        start_datetime=datetime(2026, 4, 21, tzinfo=UTC),
        end_datetime=datetime(2026, 5, 21, tzinfo=UTC),
    )

    response = asyncio.run(client.snapshot(request))

    assert response.items == []
    assert response.warnings[0].code == "market_data_empty_results"
