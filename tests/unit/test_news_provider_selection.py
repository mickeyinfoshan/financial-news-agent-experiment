from financial_news_agent.adapters.news import (
    FinnhubNewsAdapter,
    GoogleNewsRssAdapter,
    MarketauxNewsAdapter,
    MultiSourceNewsAdapter,
)
from financial_news_agent.config import AgentConfig
from financial_news_agent.pipeline import _adapter_from_config


def test_marketaux_news_provider_selects_marketaux_adapter() -> None:
    adapter = _adapter_from_config(
        AgentConfig(news_provider="marketaux", marketaux_api_key="test-token")
    )

    assert isinstance(adapter, MarketauxNewsAdapter)


def test_google_news_rss_provider_selects_keyless_rss_adapter() -> None:
    adapter = _adapter_from_config(AgentConfig(news_provider="google_news_rss"))

    assert isinstance(adapter, GoogleNewsRssAdapter)


def test_multi_news_provider_selects_finnhub_marketaux_and_google_news_adapters() -> None:
    adapter = _adapter_from_config(
        AgentConfig(
            news_provider="multi",
            finnhub_api_key="finnhub-token",
            marketaux_api_key="marketaux-token",
        )
    )

    assert isinstance(adapter, MultiSourceNewsAdapter)
    assert [child.capabilities.provider for child in adapter.adapters] == [
        "finnhub",
        "marketaux",
        "google_news_rss",
    ]
    assert isinstance(adapter.adapters[0], FinnhubNewsAdapter)
    assert isinstance(adapter.adapters[1], MarketauxNewsAdapter)
    assert isinstance(adapter.adapters[2], GoogleNewsRssAdapter)
