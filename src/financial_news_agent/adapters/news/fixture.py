"""Fixture-backed news adapter for deterministic offline tests."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from financial_news_agent.adapters.news.base import (
    NewsProviderCapabilities,
    NewsSearchRequest,
    NewsSearchResult,
)
from financial_news_agent.models import SourceItem, SourceType

STOPWORDS = {
    "about",
    "after",
    "and",
    "are",
    "did",
    "demand",
    "developments",
    "earnings",
    "financial",
    "for",
    "from",
    "happen",
    "happened",
    "has",
    "have",
    "hidden",
    "into",
    "last",
    "latest",
    "market",
    "month",
    "news",
    "over",
    "reaction",
    "reason",
    "regulation",
    "revenue",
    "the",
    "this",
    "what",
    "why",
    "will",
    "with",
}


class FixtureNewsAdapter:
    """Load source items from a JSON fixture and apply simple request filtering."""

    capabilities = NewsProviderCapabilities(
        provider="fixture",
        supports_ticker_news=True,
        supports_keyword_search=True,
        supports_industry_query=True,
        uses_query_text=True,
        requires_api_key=False,
    )

    def __init__(self, fixture_path: Path | str) -> None:
        self.fixture_path = Path(fixture_path)
        self._items: list[SourceItem] | None = None

    async def search(self, request: NewsSearchRequest) -> NewsSearchResult:
        items = self._load_items()
        filtered = [item for item in items if self._matches_request(item, request)]
        filtered.sort(key=lambda item: item.published_at or item.retrieved_at, reverse=True)
        return NewsSearchResult(items=filtered[: request.limit])

    def _load_items(self) -> list[SourceItem]:
        if self._items is not None:
            return self._items

        with self.fixture_path.open(encoding="utf-8") as fixture_file:
            payload = json.load(fixture_file)

        provider = payload.get("provider", "fixture")
        retrieved_at = payload.get("retrieved_at") or datetime.now(UTC).isoformat()
        items: list[SourceItem] = []
        for raw_item in payload.get("items", []):
            raw_payload: dict[str, Any] = dict(raw_item)
            metadata = dict(raw_item.get("metadata", {}))
            metadata.setdefault("fixture", True)
            items.append(
                SourceItem(
                    source_id=raw_item["source_id"],
                    source_type=SourceType.NEWS,
                    provider=raw_item.get("provider", provider),
                    title=raw_item["title"],
                    url=raw_item.get("url"),
                    published_at=raw_item.get("published_at"),
                    retrieved_at=raw_item.get("retrieved_at", retrieved_at),
                    excerpt=raw_item["excerpt"],
                    raw_payload=raw_payload,
                    metadata=metadata,
                )
            )

        self._items = items
        return items

    @staticmethod
    def _matches_request(item: SourceItem, request: NewsSearchRequest) -> bool:
        if (
            request.start_datetime
            and item.published_at
            and item.published_at < request.start_datetime
        ):
            return False
        if request.end_datetime and item.published_at and item.published_at > request.end_datetime:
            return False

        haystack_parts = [
            item.title,
            item.excerpt,
            " ".join(item.metadata.get("symbols", [])),
            " ".join(item.metadata.get("topics", [])),
        ]
        haystack = " ".join(haystack_parts).lower()

        if request.tickers and any(ticker.lower() in haystack for ticker in request.tickers):
            return True

        query_terms = [
            term.lower()
            for term in request.query.split()
            if len(term) > 2 and term.lower() not in STOPWORDS
        ]
        return any(term in haystack for term in query_terms)
