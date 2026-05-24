"""Production-shaped Finnhub news adapter for Stage 3."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Any

import httpx

from financial_news_agent.adapters.news.base import (
    NewsProviderCapabilities,
    NewsSearchRequest,
    NewsSearchResult,
)
from financial_news_agent.models import RunWarning, SourceItem, SourceType

LONG_WINDOW_MIN_DAYS = 14
TARGET_SUBWINDOW_DAYS = 7
MAX_SUBWINDOWS = 4


class FinnhubNewsAdapter:
    """Fetch company news from Finnhub with bounded retries and structured warnings."""

    capabilities = NewsProviderCapabilities(
        provider="finnhub",
        supports_ticker_news=True,
        supports_keyword_search=False,
        supports_industry_query=False,
        uses_query_text=False,
        requires_api_key=True,
    )

    def __init__(
        self,
        *,
        api_key: str | None,
        base_url: str = "https://finnhub.io/api/v1",
        timeout_seconds: float = 10.0,
        max_attempts: int = 2,
        stale_after_days: int = 3,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.api_key = api_key.strip() if api_key else None
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.max_attempts = max(1, max_attempts)
        self.stale_after = timedelta(days=stale_after_days)
        self.transport = transport

    async def search(self, request: NewsSearchRequest) -> NewsSearchResult:
        preflight_warning = self._preflight_warning(request)
        if preflight_warning is not None:
            return NewsSearchResult(warnings=[preflight_warning])
        if len(request.tickers) > 1:
            return await self._search_multiple_tickers(request)

        return await self._search_single_ticker(request, allow_subwindows=True)

    async def _search_single_ticker(
        self,
        request: NewsSearchRequest,
        *,
        allow_subwindows: bool,
    ) -> NewsSearchResult:
        assert self.api_key is not None
        assert request.start_datetime is not None
        assert request.end_datetime is not None

        subrequests = _subwindow_requests(request) if allow_subwindows else [request]
        headers = {"X-Finnhub-Token": self.api_key}

        async with httpx.AsyncClient(
            timeout=self.timeout_seconds,
            transport=self.transport,
        ) as client:
            if len(subrequests) == 1:
                return await self._search_single_ticker_window(
                    client,
                    subrequests[0],
                    headers=headers,
                    select_items=True,
                    coverage_warnings=True,
                )
            return await self._search_single_ticker_subwindows(
                client,
                request,
                subrequests,
                headers=headers,
            )

    async def _search_single_ticker_window(
        self,
        client: httpx.AsyncClient,
        request: NewsSearchRequest,
        *,
        headers: dict[str, str],
        select_items: bool,
        coverage_warnings: bool,
    ) -> NewsSearchResult:
        assert request.start_datetime is not None
        assert request.end_datetime is not None

        params = {
            "symbol": request.tickers[0],
            "from": request.start_datetime.date().isoformat(),
            "to": request.end_datetime.date().isoformat(),
        }
        warning: RunWarning | None = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                response = await client.get(
                    f"{self.base_url}/company-news",
                    params=params,
                    headers=headers,
                )
            except httpx.TimeoutException as error:
                warning = self._transport_warning(
                    "news_provider_timeout",
                    "Finnhub company-news request timed out.",
                    error,
                    attempt,
                )
                if attempt < self.max_attempts:
                    continue
                return NewsSearchResult(warnings=[warning])
            except httpx.TransportError as error:
                warning = self._transport_warning(
                    "news_provider_transport_error",
                    "Finnhub company-news request failed before receiving a response.",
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
                            message="Finnhub company-news response was not valid JSON.",
                            provider="finnhub",
                            retryable=False,
                            metadata={"error": str(error), "attempt": attempt},
                        )
                    ]
                )

            return self._result_from_payload(
                payload,
                request,
                attempt,
                select_items=select_items,
                coverage_warnings=coverage_warnings,
            )

        return NewsSearchResult(warnings=[warning] if warning is not None else [])

    async def _search_single_ticker_subwindows(
        self,
        client: httpx.AsyncClient,
        request: NewsSearchRequest,
        subrequests: list[NewsSearchRequest],
        *,
        headers: dict[str, str],
    ) -> NewsSearchResult:
        results = [
            await self._search_single_ticker_window(
                client,
                subrequest,
                headers=headers,
                select_items=False,
                coverage_warnings=False,
            )
            for subrequest in subrequests
        ]
        warnings = [
            warning
            for result in results
            for warning in result.warnings
        ]
        items = _dedupe_and_sort_items(
            [
                item
                for result in results
                for item in result.items
            ]
        )
        selected_items = _select_company_news_items(items, request)
        if selected_items:
            selected_items = [
                item.model_copy(
                    update={
                        "metadata": {
                            **item.metadata,
                            "retrieval_strategy": "date_subwindows",
                            "subwindow_count": len(subrequests),
                        }
                    }
                )
                for item in selected_items
            ]
        warnings.extend(
            self._coverage_warnings(
                items,
                selected_items,
                request,
                metadata={"subwindow_count": len(subrequests)},
            )
        )
        return NewsSearchResult(items=selected_items, warnings=warnings)

    async def _search_multiple_tickers(
        self,
        request: NewsSearchRequest,
    ) -> NewsSearchResult:
        results = [
            await self._search_single_ticker(
                request.model_copy(update={"tickers": [ticker]}),
                allow_subwindows=False,
            )
            for ticker in request.tickers
        ]
        warnings = [
            warning
            for result in results
            for warning in result.warnings
        ]
        items = _dedupe_and_sort_items(
            [
                item
                for result in results
                for item in result.items
            ]
        )
        return NewsSearchResult(items=items[: request.limit], warnings=warnings)

    def _preflight_warning(self, request: NewsSearchRequest) -> RunWarning | None:
        if self.api_key is None:
            return RunWarning(
                code="news_provider_missing_api_key",
                message="FINNHUB_API_KEY is not configured; live news search was skipped.",
                provider="finnhub",
                retryable=False,
            )
        if not request.tickers:
            return RunWarning(
                code="news_provider_missing_ticker",
                message="Finnhub company-news requires at least one ticker.",
                provider="finnhub",
                retryable=False,
            )
        if request.start_datetime is None or request.end_datetime is None:
            return RunWarning(
                code="news_provider_missing_date_window",
                message="Finnhub company-news requires a bounded date window.",
                provider="finnhub",
                retryable=False,
            )
        return None

    def _result_from_payload(
        self,
        payload: Any,
        request: NewsSearchRequest,
        attempt: int,
        *,
        select_items: bool,
        coverage_warnings: bool,
    ) -> NewsSearchResult:
        if not isinstance(payload, list):
            return NewsSearchResult(
                warnings=[
                    RunWarning(
                        code="news_provider_unexpected_payload",
                        message="Finnhub company-news returned a non-list payload.",
                        provider="finnhub",
                        retryable=False,
                        metadata={"attempt": attempt, "payload_type": type(payload).__name__},
                    )
                ]
            )

        warnings: list[RunWarning] = []
        items: list[SourceItem] = []
        for raw_item in payload:
            if not isinstance(raw_item, dict):
                warnings.append(
                    RunWarning(
                        code="news_provider_item_parse_error",
                        message="Finnhub company-news item was not an object and was skipped.",
                        provider="finnhub",
                        retryable=False,
                        metadata={"item_type": type(raw_item).__name__},
                    )
                )
                continue
            try:
                items.append(self._source_item_from_payload(raw_item, ticker=request.tickers[0]))
            except (KeyError, TypeError, ValueError) as error:
                warnings.append(
                    RunWarning(
                        code="news_provider_item_parse_error",
                        message=(
                            "Finnhub company-news item could not be normalized "
                            "and was skipped."
                        ),
                        provider="finnhub",
                        retryable=False,
                        metadata={"error": str(error), "raw_id": raw_item.get("id")},
                    )
                )

        selected_items = (
            _select_company_news_items(items, request)
            if select_items
            else _dedupe_and_sort_items(items)
        )

        if coverage_warnings:
            warnings.extend(
                self._coverage_warnings(
                    items,
                    selected_items,
                    request,
                    metadata={"attempt": attempt},
                )
            )

        return NewsSearchResult(items=selected_items, warnings=warnings)

    def _coverage_warnings(
        self,
        items: list[SourceItem],
        selected_items: list[SourceItem],
        request: NewsSearchRequest,
        *,
        metadata: dict[str, object],
    ) -> list[RunWarning]:
        if not items:
            return [
                RunWarning(
                    code="news_provider_empty_results",
                    message="Finnhub company-news returned no usable articles for the request.",
                    provider="finnhub",
                    retryable=False,
                    metadata={**metadata, "ticker": request.tickers[0]},
                )
            ]
        if request.end_datetime is None or not selected_items:
            return []

        newest = max(item.published_at or item.retrieved_at for item in selected_items)
        if newest >= request.end_datetime - self.stale_after:
            return []
        return [
            RunWarning(
                code="news_provider_stale_results",
                message=(
                    "Finnhub company-news returned articles older than "
                    "the freshness window."
                ),
                provider="finnhub",
                retryable=False,
                metadata={
                    **metadata,
                    "newest_published_at": newest.isoformat(),
                    "end_datetime": request.end_datetime.isoformat(),
                    "stale_after_days": self.stale_after.days,
                },
            )
        ]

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
            provider="finnhub",
            retryable=True,
            metadata={"attempt": attempt, "error": str(error)},
        )

    @staticmethod
    def _http_warning(response: httpx.Response, attempt: int) -> RunWarning:
        code = "news_provider_http_error"
        message = "Finnhub company-news returned an HTTP error."
        retryable = response.status_code in {408, 429, 500, 502, 503, 504}
        if response.status_code in {401, 403}:
            code = "news_provider_auth_error"
            message = "Finnhub rejected the configured API key."
            retryable = False
        elif response.status_code == 429:
            code = "news_provider_quota_error"
            message = "Finnhub rate limit or quota was reached."

        return RunWarning(
            code=code,
            message=message,
            provider="finnhub",
            retryable=retryable,
            metadata={"status_code": response.status_code, "attempt": attempt},
        )


def _select_company_news_items(
    items: list[SourceItem],
    request: NewsSearchRequest,
) -> list[SourceItem]:
    sorted_items = sorted(
        items,
        key=lambda item: item.published_at or item.retrieved_at,
        reverse=True,
    )
    if len(sorted_items) <= request.limit:
        return sorted_items
    if not _should_temporally_diversify(request):
        return sorted_items[: request.limit]

    selected_indexes = _evenly_spaced_indexes(len(sorted_items), request.limit)
    selected_by_index = {index: sorted_items[index] for index in selected_indexes}
    for index, item in enumerate(sorted_items):
        if len(selected_by_index) >= request.limit:
            break
        selected_by_index.setdefault(index, item)

    selected = sorted(
        selected_by_index.values(),
        key=lambda item: item.published_at or item.retrieved_at,
        reverse=True,
    )
    return [
        item.model_copy(
            update={
                "metadata": {
                    **item.metadata,
                    "selection_strategy": "temporal_diversity",
                }
            }
        )
        for item in selected[: request.limit]
    ]


def _should_temporally_diversify(request: NewsSearchRequest) -> bool:
    if request.start_datetime is None or request.end_datetime is None:
        return False
    window_days = (request.end_datetime - request.start_datetime).total_seconds() / 86400
    return window_days >= 7 and request.limit >= 3


def _subwindow_requests(request: NewsSearchRequest) -> list[NewsSearchRequest]:
    if request.start_datetime is None or request.end_datetime is None:
        return [request]

    start_date = request.start_datetime.date()
    end_date = request.end_datetime.date()
    window_days = (end_date - start_date).days + 1
    if window_days < LONG_WINDOW_MIN_DAYS or request.limit < 3:
        return [request]

    subwindow_count = min(
        MAX_SUBWINDOWS,
        max(2, _ceil_div(window_days, TARGET_SUBWINDOW_DAYS)),
    )
    subwindow_days = _ceil_div(window_days, subwindow_count)
    subrequests: list[NewsSearchRequest] = []
    for index in range(subwindow_count):
        sub_start_date = start_date + timedelta(days=index * subwindow_days)
        if sub_start_date > end_date:
            break
        sub_end_date = min(
            start_date + timedelta(days=((index + 1) * subwindow_days) - 1),
            end_date,
        )
        subrequests.append(
            request.model_copy(
                update={
                    "start_datetime": _datetime_for_date(
                        request.start_datetime,
                        sub_start_date,
                    ),
                    "end_datetime": _datetime_for_date(
                        request.end_datetime,
                        sub_end_date,
                    ),
                }
            )
        )

    return subrequests if len(subrequests) > 1 else [request]


def _datetime_for_date(template: datetime, date_value: date) -> datetime:
    return datetime(
        date_value.year,
        date_value.month,
        date_value.day,
        tzinfo=template.tzinfo or UTC,
    )


def _ceil_div(numerator: int, denominator: int) -> int:
    return -(-numerator // denominator)


def _evenly_spaced_indexes(item_count: int, limit: int) -> list[int]:
    if limit <= 1:
        return [0]
    return sorted(
        {
            round(position * (item_count - 1) / (limit - 1))
            for position in range(limit)
        }
    )


def _dedupe_and_sort_items(items: list[SourceItem]) -> list[SourceItem]:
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
