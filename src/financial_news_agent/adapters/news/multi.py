"""Multi-source news adapter with capability-aware routing."""

from __future__ import annotations

import asyncio
from collections.abc import Sequence

from financial_news_agent.adapters.news.base import (
    NewsAdapter,
    NewsProviderCapabilities,
    NewsSearchRequest,
    NewsSearchResult,
    provider_supports_request,
)
from financial_news_agent.models import RunWarning, SourceItem


class MultiSourceNewsAdapter:
    """Query all capable news adapters and merge their results."""

    def __init__(self, adapters: Sequence[NewsAdapter]) -> None:
        if not adapters:
            raise ValueError("at least one news adapter is required")
        self.adapters = tuple(adapters)

    @property
    def capabilities(self) -> NewsProviderCapabilities:
        capabilities = [adapter.capabilities for adapter in self.adapters]
        return NewsProviderCapabilities(
            provider="multi",
            supports_ticker_news=any(item.supports_ticker_news for item in capabilities),
            supports_keyword_search=any(item.supports_keyword_search for item in capabilities),
            supports_industry_query=any(item.supports_industry_query for item in capabilities),
            uses_query_text=any(item.uses_query_text for item in capabilities),
            requires_api_key=any(item.requires_api_key for item in capabilities),
        )

    async def search(self, request: NewsSearchRequest) -> NewsSearchResult:
        capable_adapters = [
            adapter
            for adapter in self.adapters
            if provider_supports_request(adapter.capabilities, request)
        ]
        if not capable_adapters:
            return NewsSearchResult(
                warnings=[
                    RunWarning(
                        code="news_provider_unsupported",
                        message="No configured news provider can satisfy this request.",
                        retryable=False,
                        metadata={
                            "providers": [
                                adapter.capabilities.provider for adapter in self.adapters
                            ],
                            "tickers": request.tickers,
                        },
                    )
                ]
            )

        results = await asyncio.gather(
            *[
                _search_adapter(adapter, _request_for_adapter(adapter, request))
                for adapter in capable_adapters
            ]
        )
        warnings = [
            warning
            for result in results
            for warning in result.warnings
        ]
        merged_items = _dedupe_and_sort(
            [
                item
                for result in results
                for item in result.items
            ]
        )
        return NewsSearchResult(items=merged_items[: request.limit], warnings=warnings)

    def query_usable_providers(self, request: NewsSearchRequest) -> list[str]:
        return [
            adapter.capabilities.provider
            for adapter in self.adapters
            if (
                adapter.capabilities.uses_query_text
                and provider_supports_request(adapter.capabilities, request)
            )
        ]

    def supported_providers(self, request: NewsSearchRequest) -> list[str]:
        return [
            adapter.capabilities.provider
            for adapter in self.adapters
            if provider_supports_request(adapter.capabilities, request)
        ]


async def _search_adapter(
    adapter: NewsAdapter,
    request: NewsSearchRequest,
) -> NewsSearchResult:
    try:
        return await adapter.search(request)
    except Exception as error:
        return NewsSearchResult(
            warnings=[
                RunWarning(
                    code="news_provider_error",
                    message=f"{adapter.capabilities.provider} news adapter failed: {error}",
                    provider=adapter.capabilities.provider,
                    retryable=True,
                    metadata={"error": str(error)},
                )
            ]
        )


def _request_for_adapter(
    adapter: NewsAdapter,
    request: NewsSearchRequest,
) -> NewsSearchRequest:
    if (
        len(request.tickers) > 1
        and adapter.capabilities.uses_query_text
        and adapter.capabilities.supports_industry_query
    ):
        return request.model_copy(update={"tickers": []})
    return request


def _dedupe_and_sort(items: list[SourceItem]) -> list[SourceItem]:
    seen: set[str] = set()
    deduped: list[SourceItem] = []
    for item in items:
        key = item.url or f"{item.provider}:{item.source_id}"
        if key in seen:
            continue
        seen.add(key)
        deduped.append(item)
    return sorted(
        deduped,
        key=lambda item: item.published_at or item.retrieved_at,
        reverse=True,
    )
