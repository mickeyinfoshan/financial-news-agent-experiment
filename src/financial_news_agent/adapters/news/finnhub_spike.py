"""Thin Finnhub company-news spike behind the NewsAdapter shape."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import httpx

from financial_news_agent.adapters.news.base import NewsSearchRequest, NewsSearchResult
from financial_news_agent.models import SourceItem, SourceType


class FinnhubCompanyNewsSpikeAdapter:
    """Minimal live-provider spike; production retries/warnings come in Stage 3."""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str = "https://finnhub.io/api/v1",
        timeout_seconds: float = 10.0,
    ) -> None:
        if not api_key.strip():
            raise ValueError("api_key is required for FinnhubCompanyNewsSpikeAdapter")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    async def search(self, request: NewsSearchRequest) -> NewsSearchResult:
        if not request.tickers:
            raise ValueError("Finnhub company-news search requires at least one ticker")
        if request.start_datetime is None or request.end_datetime is None:
            raise ValueError("Finnhub company-news search requires a bounded date window")

        params = {
            "symbol": request.tickers[0],
            "from": request.start_datetime.date().isoformat(),
            "to": request.end_datetime.date().isoformat(),
            "token": self.api_key,
        }
        async with httpx.AsyncClient(timeout=self.timeout_seconds) as client:
            response = await client.get(f"{self.base_url}/company-news", params=params)
            response.raise_for_status()
            payload = response.json()

        items = [
            self._source_item_from_payload(raw_item, ticker=request.tickers[0])
            for raw_item in payload[: request.limit]
        ]
        return NewsSearchResult(items=items)

    @staticmethod
    def _source_item_from_payload(raw_item: dict[str, Any], *, ticker: str) -> SourceItem:
        published_at = datetime.fromtimestamp(raw_item["datetime"], tz=UTC)
        source_id = f"finnhub-{ticker}-{raw_item['id']}"
        return SourceItem(
            source_id=source_id,
            source_type=SourceType.NEWS,
            provider="finnhub",
            title=raw_item["headline"],
            url=raw_item.get("url"),
            published_at=published_at,
            retrieved_at=datetime.now(UTC),
            excerpt=raw_item.get("summary") or raw_item["headline"],
            raw_payload=raw_item,
            metadata={
                "category": raw_item.get("category"),
                "image": raw_item.get("image"),
                "related": raw_item.get("related"),
                "source": raw_item.get("source"),
                "symbols": [ticker],
            },
        )
