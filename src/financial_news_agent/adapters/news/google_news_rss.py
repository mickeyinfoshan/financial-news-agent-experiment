"""Google News RSS keyword adapter."""

from __future__ import annotations

import hashlib
import html
import re
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from math import ceil
from typing import Any

import httpx

from financial_news_agent.adapters.news.base import (
    NewsProviderCapabilities,
    NewsSearchRequest,
    NewsSearchResult,
)
from financial_news_agent.models import RunWarning, SourceItem, SourceType


class GoogleNewsRssAdapter:
    """Fetch keyword news from Google News RSS without provider credentials."""

    capabilities = NewsProviderCapabilities(
        provider="google_news_rss",
        supports_ticker_news=True,
        supports_keyword_search=True,
        supports_industry_query=True,
        uses_query_text=True,
        requires_api_key=False,
    )

    def __init__(
        self,
        *,
        base_url: str = "https://news.google.com/rss/search",
        timeout_seconds: float = 10.0,
        max_limit: int = 5,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.base_url = base_url
        self.timeout_seconds = timeout_seconds
        self.max_limit = max(1, max_limit)
        self.transport = transport

    async def search(self, request: NewsSearchRequest) -> NewsSearchResult:
        params = self._params(request)
        async with httpx.AsyncClient(
            timeout=self.timeout_seconds,
            transport=self.transport,
            follow_redirects=True,
        ) as client:
            try:
                response = await client.get(self.base_url, params=params)
            except httpx.TimeoutException as error:
                return NewsSearchResult(
                    warnings=[
                        _warning(
                            "news_provider_timeout",
                            "Google News RSS request timed out.",
                            retryable=True,
                            metadata={"error": str(error)},
                        )
                    ]
                )
            except httpx.TransportError as error:
                return NewsSearchResult(
                    warnings=[
                        _warning(
                            "news_provider_transport_error",
                            "Google News RSS request failed before receiving a response.",
                            retryable=True,
                            metadata={"error": str(error)},
                        )
                    ]
                )

        if response.is_error:
            return NewsSearchResult(warnings=[_http_warning(response)])

        try:
            root = ET.fromstring(response.text)
        except ET.ParseError as error:
            return NewsSearchResult(
                warnings=[
                    _warning(
                        "news_provider_invalid_xml",
                        "Google News RSS response was not valid XML.",
                        metadata={"error": str(error)},
                    )
                ]
            )

        items = [
            _source_item_from_xml(item, request=request)
            for item in root.findall("./channel/item")[: min(request.limit, self.max_limit)]
        ]
        items = [item for item in items if item is not None]
        if not items:
            return NewsSearchResult(
                warnings=[
                    _warning(
                        "news_provider_empty_results",
                        "Google News RSS returned no usable articles for the request.",
                        metadata={"query": params["q"]},
                    )
                ]
            )
        return NewsSearchResult(items=items)

    def _params(self, request: NewsSearchRequest) -> dict[str, str]:
        query = _query_with_window(request)
        locale = _locale_params(query)
        return {
            "q": query,
            **locale,
        }


def _query_with_window(request: NewsSearchRequest) -> str:
    tickers = request.tickers if len(request.tickers) <= 1 else []
    query_parts = [request.query, *tickers]
    query = " ".join(part.strip() for part in query_parts if part.strip())
    lower_query = query.lower()
    if "when:" in lower_query or "after:" in lower_query or "before:" in lower_query:
        return query
    window_days = _window_days(request)
    if window_days is None:
        return query
    return f"{query} when:{window_days}d"


def _window_days(request: NewsSearchRequest) -> int | None:
    if request.start_datetime is None or request.end_datetime is None:
        return None
    seconds = (request.end_datetime - request.start_datetime).total_seconds()
    if seconds <= 0:
        return 1
    return max(1, ceil(seconds / 86400))


def _locale_params(query: str) -> dict[str, str]:
    if _contains_cjk(query):
        return {
            "hl": "zh-CN",
            "gl": "CN",
            "ceid": "CN:zh-Hans",
        }
    return {
        "hl": "en-US",
        "gl": "US",
        "ceid": "US:en",
    }


def _contains_cjk(value: str) -> bool:
    return any("\u4e00" <= char <= "\u9fff" for char in value)


def _source_item_from_xml(
    item: ET.Element,
    *,
    request: NewsSearchRequest,
) -> SourceItem | None:
    title = _text(item, "title")
    link = _text(item, "link")
    if title is None:
        return None
    description = _clean_html(_text(item, "description") or "")
    excerpt = description or title
    published_at = _parse_pub_date(_text(item, "pubDate"))
    source = item.find("source")
    source_name = source.text.strip() if source is not None and source.text else None
    raw_payload: dict[str, Any] = {
        "title": title,
        "link": link,
        "pubDate": _text(item, "pubDate"),
        "description": _text(item, "description"),
        "source": source_name,
    }
    return SourceItem(
        source_id=f"google-news-rss-{_stable_id(title=title, link=link)}",
        source_type=SourceType.NEWS,
        provider="google_news_rss",
        title=title,
        url=link,
        published_at=published_at,
        retrieved_at=datetime.now(UTC),
        excerpt=excerpt,
        raw_payload=raw_payload,
        metadata={
            "source": source_name,
            "query": request.query,
            "symbols": request.tickers,
        },
    )


def _text(item: ET.Element, tag: str) -> str | None:
    value = item.findtext(tag)
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _clean_html(value: str) -> str:
    without_tags = re.sub(r"<[^>]+>", " ", value)
    normalized = re.sub(r"\s+", " ", html.unescape(without_tags)).strip()
    return normalized


def _parse_pub_date(value: str | None) -> datetime | None:
    if value is None:
        return None
    parsed = parsedate_to_datetime(value)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed


def _stable_id(*, title: str, link: str | None) -> str:
    digest = hashlib.sha256(f"{title}|{link or ''}".encode()).hexdigest()
    return digest[:16]


def _http_warning(response: httpx.Response) -> RunWarning:
    code = "news_provider_http_error"
    message = "Google News RSS returned an HTTP error."
    retryable = response.status_code in {408, 429, 500, 502, 503, 504}
    if response.status_code == 429:
        code = "news_provider_quota_error"
        message = "Google News RSS rate limit was reached."
    return _warning(
        code,
        message,
        retryable=retryable,
        metadata={"status_code": response.status_code},
    )


def _warning(
    code: str,
    message: str,
    *,
    retryable: bool = False,
    metadata: dict[str, Any] | None = None,
) -> RunWarning:
    return RunWarning(
        code=code,
        message=message,
        provider="google_news_rss",
        retryable=retryable,
        metadata=metadata or {},
    )
