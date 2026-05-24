"""Marketaux keyword and financial-news adapter."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

import httpx

from financial_news_agent.adapters.news.base import (
    NewsProviderCapabilities,
    NewsSearchRequest,
    NewsSearchResult,
)
from financial_news_agent.models import RunWarning, SourceItem, SourceType


class MarketauxNewsAdapter:
    """Fetch financial news from Marketaux with structured provider warnings."""

    capabilities = NewsProviderCapabilities(
        provider="marketaux",
        supports_ticker_news=True,
        supports_keyword_search=True,
        supports_industry_query=True,
        uses_query_text=True,
        requires_api_key=True,
    )

    def __init__(
        self,
        *,
        api_key: str | None,
        base_url: str = "https://api.marketaux.com/v1",
        timeout_seconds: float = 10.0,
        max_attempts: int = 2,
        max_limit: int = 3,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.api_key = api_key.strip() if api_key else None
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.max_attempts = max(1, max_attempts)
        self.max_limit = max(1, max_limit)
        self.transport = transport

    async def search(self, request: NewsSearchRequest) -> NewsSearchResult:
        preflight_warning = self._preflight_warning()
        if preflight_warning is not None:
            return NewsSearchResult(warnings=[preflight_warning])

        assert self.api_key is not None
        params = self._params(request)
        warning: RunWarning | None = None
        async with httpx.AsyncClient(
            timeout=self.timeout_seconds,
            transport=self.transport,
        ) as client:
            for attempt in range(1, self.max_attempts + 1):
                try:
                    response = await client.get(f"{self.base_url}/news/all", params=params)
                except httpx.TimeoutException as error:
                    warning = self._transport_warning(
                        "news_provider_timeout",
                        "Marketaux news request timed out.",
                        error,
                        attempt,
                    )
                    if attempt < self.max_attempts:
                        continue
                    return NewsSearchResult(warnings=[warning])
                except httpx.TransportError as error:
                    warning = self._transport_warning(
                        "news_provider_transport_error",
                        "Marketaux news request failed before receiving a response.",
                        error,
                        attempt,
                    )
                    if attempt < self.max_attempts:
                        continue
                    return NewsSearchResult(warnings=[warning])

                if (
                    response.status_code in {429, 500, 502, 503, 504}
                    and attempt < self.max_attempts
                ):
                    warning = self._http_warning(response, attempt)
                    continue
                if response.is_error:
                    return NewsSearchResult(warnings=[self._http_warning(response, attempt)])

                try:
                    payload = response.json()
                except ValueError as error:
                    return NewsSearchResult(
                        warnings=[
                            RunWarning(
                                code="news_provider_invalid_json",
                                message="Marketaux news response was not valid JSON.",
                                provider="marketaux",
                                retryable=False,
                                metadata={"error": str(error), "attempt": attempt},
                            )
                        ]
                    )

                return self._result_from_payload(payload, attempt)

        return NewsSearchResult(warnings=[warning] if warning is not None else [])

    def _preflight_warning(self) -> RunWarning | None:
        if self.api_key is None:
            return RunWarning(
                code="news_provider_missing_api_key",
                message="MARKETAUX_API_KEY is not configured; Marketaux news search was skipped.",
                provider="marketaux",
                retryable=False,
            )
        return None

    def _params(self, request: NewsSearchRequest) -> dict[str, str | int]:
        params: dict[str, str | int] = {
            "api_token": self.api_key or "",
            "search": request.query,
            "limit": min(request.limit, self.max_limit),
            "group_similar": "true",
        }
        if request.tickers:
            params["symbols"] = ",".join(request.tickers)
            params["filter_entities"] = "true"
            params["must_have_entities"] = "true"
        if request.start_datetime is not None:
            params["published_after"] = _format_marketaux_datetime(request.start_datetime)
        if request.end_datetime is not None:
            params["published_before"] = _format_marketaux_datetime(request.end_datetime)
        return params

    def _result_from_payload(self, payload: Any, attempt: int) -> NewsSearchResult:
        if not isinstance(payload, dict):
            return NewsSearchResult(
                warnings=[
                    RunWarning(
                        code="news_provider_unexpected_payload",
                        message="Marketaux news returned a non-object payload.",
                        provider="marketaux",
                        retryable=False,
                        metadata={"attempt": attempt, "payload_type": type(payload).__name__},
                    )
                ]
            )
        raw_items = payload.get("data")
        if not isinstance(raw_items, list):
            return NewsSearchResult(
                warnings=[
                    RunWarning(
                        code="news_provider_unexpected_payload",
                        message="Marketaux news payload did not include a data list.",
                        provider="marketaux",
                        retryable=False,
                        metadata={"attempt": attempt},
                    )
                ]
            )

        warnings: list[RunWarning] = []
        items: list[SourceItem] = []
        for raw_item in raw_items:
            if not isinstance(raw_item, dict):
                warnings.append(
                    RunWarning(
                        code="news_provider_item_parse_error",
                        message="Marketaux news item was not an object and was skipped.",
                        provider="marketaux",
                        retryable=False,
                        metadata={"item_type": type(raw_item).__name__},
                    )
                )
                continue
            try:
                items.append(self._source_item_from_payload(raw_item))
            except (KeyError, TypeError, ValueError) as error:
                warnings.append(
                    RunWarning(
                        code="news_provider_item_parse_error",
                        message="Marketaux news item could not be normalized and was skipped.",
                        provider="marketaux",
                        retryable=False,
                        metadata={"error": str(error), "raw_id": raw_item.get("uuid")},
                    )
                )

        if not items:
            warnings.append(
                RunWarning(
                    code="news_provider_empty_results",
                    message="Marketaux news returned no usable articles for the request.",
                    provider="marketaux",
                    retryable=False,
                    metadata={"attempt": attempt},
                )
            )
        return NewsSearchResult(items=items, warnings=warnings)

    @staticmethod
    def _source_item_from_payload(raw_item: dict[str, Any]) -> SourceItem:
        source_id = f"marketaux-{raw_item['uuid']}"
        excerpt = _first_text(
            raw_item.get("snippet"),
            raw_item.get("description"),
            raw_item["title"],
        )
        entities = [entity for entity in raw_item.get("entities", []) if isinstance(entity, dict)]
        return SourceItem(
            source_id=source_id,
            source_type=SourceType.NEWS,
            provider="marketaux",
            title=raw_item["title"],
            url=raw_item.get("url"),
            published_at=_parse_marketaux_datetime(raw_item.get("published_at")),
            retrieved_at=datetime.now(UTC),
            excerpt=excerpt,
            raw_payload=raw_item,
            metadata={
                "source": raw_item.get("source"),
                "language": raw_item.get("language"),
                "keywords": raw_item.get("keywords"),
                "relevance_score": raw_item.get("relevance_score"),
                "symbols": _entity_values(entities, "symbol"),
                "entity_names": _entity_values(entities, "name"),
                "industries": _entity_values(entities, "industry"),
                "countries": _entity_values(entities, "country"),
                "entity_count": len(entities),
            },
        )

    @staticmethod
    def _transport_warning(
        code: str,
        message: str,
        error: Exception,
        attempt: int,
    ) -> RunWarning:
        return RunWarning(
            code=code,
            message=message,
            provider="marketaux",
            retryable=True,
            metadata={"attempt": attempt, "error": str(error)},
        )

    @staticmethod
    def _http_warning(response: httpx.Response, attempt: int) -> RunWarning:
        code = "news_provider_http_error"
        message = "Marketaux news returned an HTTP error."
        retryable = response.status_code in {408, 429, 500, 502, 503, 504}
        if response.status_code == 401:
            code = "news_provider_auth_error"
            message = "Marketaux rejected the configured API key."
            retryable = False
        elif response.status_code == 402:
            code = "news_provider_quota_error"
            message = "Marketaux usage limit was reached."
            retryable = True
        elif response.status_code == 403:
            code = "news_provider_access_restricted"
            message = "Marketaux access to the endpoint is restricted for this plan."
            retryable = False
        elif response.status_code == 429:
            code = "news_provider_quota_error"
            message = "Marketaux rate limit or quota was reached."

        return RunWarning(
            code=code,
            message=message,
            provider="marketaux",
            retryable=retryable,
            metadata={"status_code": response.status_code, "attempt": attempt},
        )


def _format_marketaux_datetime(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).strftime("%Y-%m-%dT%H:%M")


def _parse_marketaux_datetime(value: object) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed


def _first_text(*values: object) -> str:
    for value in values:
        if isinstance(value, str) and value.strip():
            return value.strip()
    raise ValueError("expected at least one non-empty text field")


def _entity_values(entities: list[dict[str, Any]], key: str) -> list[str]:
    values = [str(entity[key]).strip() for entity in entities if str(entity.get(key, "")).strip()]
    return sorted(set(values))
