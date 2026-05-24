import asyncio
from datetime import UTC, datetime

import httpx

from financial_news_agent.adapters.news import GoogleNewsRssAdapter, NewsSearchRequest

AS_OF = datetime(2026, 5, 24, tzinfo=UTC)


def test_google_news_rss_adapter_parses_items_and_adds_window_query() -> None:
    captured_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured_urls.append(str(request.url))
        return httpx.Response(
            200,
            text="""
            <rss>
              <channel>
                <item>
                  <title>Nvidia AI boom keeps getting bigger - Axios</title>
                  <link>https://news.google.com/rss/articles/nvidia</link>
                  <pubDate>Thu, 21 May 2026 10:13:23 GMT</pubDate>
                  <description>
                    &lt;a href=&quot;https://axios.com/nvidia&quot;&gt;Nvidia AI boom&lt;/a&gt;
                    described strong AI infrastructure demand.
                  </description>
                  <source url="https://axios.com">Axios</source>
                </item>
              </channel>
            </rss>
            """,
            headers={"content-type": "application/xml"},
        )

    adapter = GoogleNewsRssAdapter(transport=httpx.MockTransport(handler))
    request = NewsSearchRequest.recent_company_news(
        "Nvidia financial news",
        tickers=["NVDA"],
        as_of=AS_OF,
        days=30,
    )

    result = asyncio.run(adapter.search(request))

    assert result.warnings == []
    assert len(result.items) == 1
    item = result.items[0]
    assert item.provider == "google_news_rss"
    assert item.title == "Nvidia AI boom keeps getting bigger - Axios"
    assert item.published_at == datetime(2026, 5, 21, 10, 13, 23, tzinfo=UTC)
    assert item.metadata["source"] == "Axios"
    assert item.metadata["symbols"] == ["NVDA"]
    assert "strong AI infrastructure demand" in item.excerpt
    assert "<a href" not in item.excerpt
    assert "q=Nvidia+financial+news+NVDA+when%3A30d" in captured_urls[0]


def test_google_news_rss_adapter_returns_empty_results_warning() -> None:
    adapter = GoogleNewsRssAdapter(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, text="<rss><channel /></rss>")
        )
    )

    result = asyncio.run(
        adapter.search(
            NewsSearchRequest.recent_company_news(
                "renewable energy sector pressure",
                tickers=[],
                as_of=AS_OF,
            )
        )
    )

    assert result.items == []
    assert result.warnings[0].code == "news_provider_empty_results"
    assert result.warnings[0].provider == "google_news_rss"
    assert "when:30d" in result.warnings[0].metadata["query"]


def test_google_news_rss_adapter_preserves_dated_search_operators() -> None:
    captured_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured_urls.append(str(request.url))
        return httpx.Response(200, text="<rss><channel /></rss>")

    adapter = GoogleNewsRssAdapter(transport=httpx.MockTransport(handler))

    asyncio.run(
        adapter.search(
            NewsSearchRequest.recent_company_news(
                "Nvidia earnings after:2026-04-24 before:2026-05-09",
                tickers=[],
                as_of=AS_OF,
            )
        )
    )

    assert "after%3A2026-04-24+before%3A2026-05-09" in captured_urls[0]
    assert "when%3A30d" not in captured_urls[0]


def test_google_news_rss_adapter_uses_chinese_locale_for_cjk_queries() -> None:
    captured_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured_urls.append(str(request.url))
        return httpx.Response(200, text="<rss><channel /></rss>")

    adapter = GoogleNewsRssAdapter(transport=httpx.MockTransport(handler))

    asyncio.run(
        adapter.search(
            NewsSearchRequest.recent_company_news(
                "白酒 板块 最近 一个月",
                tickers=[],
                as_of=AS_OF,
            )
        )
    )

    assert "hl=zh-CN" in captured_urls[0]
    assert "gl=CN" in captured_urls[0]
    assert "ceid=CN%3Azh-Hans" in captured_urls[0]


def test_google_news_rss_adapter_does_not_conjoin_multiple_tickers() -> None:
    captured_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured_urls.append(str(request.url))
        return httpx.Response(200, text="<rss><channel /></rss>")

    adapter = GoogleNewsRssAdapter(transport=httpx.MockTransport(handler))

    asyncio.run(
        adapter.search(
            NewsSearchRequest.recent_company_news(
                "白酒板块",
                tickers=["600519", "000858"],
                as_of=AS_OF,
            )
        )
    )

    assert "q=%E7%99%BD%E9%85%92%E6%9D%BF%E5%9D%97+when%3A30d" in captured_urls[0]
    assert "600519" not in captured_urls[0]
    assert "000858" not in captured_urls[0]


def test_google_news_rss_adapter_maps_429_to_quota_warning() -> None:
    adapter = GoogleNewsRssAdapter(
        transport=httpx.MockTransport(lambda request: httpx.Response(429))
    )

    result = asyncio.run(
        adapter.search(
            NewsSearchRequest.recent_company_news(
                "Nvidia financial news",
                tickers=["NVDA"],
                as_of=AS_OF,
            )
        )
    )

    assert result.items == []
    assert result.warnings[0].code == "news_provider_quota_error"
    assert result.warnings[0].retryable is True
    assert result.warnings[0].metadata["status_code"] == 429


def test_google_news_rss_adapter_reports_invalid_xml() -> None:
    adapter = GoogleNewsRssAdapter(
        transport=httpx.MockTransport(
            lambda request: httpx.Response(200, text="<rss><channel>")
        )
    )

    result = asyncio.run(
        adapter.search(
            NewsSearchRequest.recent_company_news(
                "Tesla stock fell today",
                tickers=["TSLA"],
                as_of=AS_OF,
            )
        )
    )

    assert result.items == []
    assert result.warnings[0].code == "news_provider_invalid_xml"
    assert result.warnings[0].provider == "google_news_rss"
