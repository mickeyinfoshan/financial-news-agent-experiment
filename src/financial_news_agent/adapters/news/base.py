"""Shared contracts for news adapters."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from financial_news_agent.models import RunWarning, SourceItem


class NewsSearchRequest(BaseModel):
    query: str = Field(min_length=1)
    tickers: list[str] = Field(default_factory=list)
    start_datetime: datetime | None = None
    end_datetime: datetime | None = None
    limit: int = Field(default=10, ge=1, le=100)

    model_config = ConfigDict(extra="forbid", frozen=True)

    @field_validator("query")
    @classmethod
    def strip_query(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("query must not be blank")
        return stripped

    @field_validator("tickers")
    @classmethod
    def normalize_tickers(cls, value: list[str]) -> list[str]:
        normalized = [ticker.strip().upper() for ticker in value if ticker.strip()]
        if len(set(normalized)) != len(normalized):
            raise ValueError("tickers must be unique")
        return normalized

    @field_validator("start_datetime", "end_datetime")
    @classmethod
    def ensure_timezone(cls, value: datetime | None) -> datetime | None:
        if value is None or value.tzinfo is not None:
            return value
        return value.replace(tzinfo=UTC)

    @model_validator(mode="after")
    def validate_window(self) -> NewsSearchRequest:
        if self.start_datetime and self.end_datetime and self.start_datetime > self.end_datetime:
            raise ValueError("start_datetime must be before end_datetime")
        return self

    @classmethod
    def recent_company_news(
        cls,
        query: str,
        *,
        tickers: list[str],
        as_of: datetime | None = None,
        days: int = 30,
        limit: int = 10,
    ) -> NewsSearchRequest:
        end_datetime = as_of or datetime.now(UTC)
        if end_datetime.tzinfo is None:
            end_datetime = end_datetime.replace(tzinfo=UTC)
        return cls(
            query=query,
            tickers=tickers,
            start_datetime=end_datetime - timedelta(days=days),
            end_datetime=end_datetime,
            limit=limit,
        )


class NewsSearchResult(BaseModel):
    items: list[SourceItem] = Field(default_factory=list)
    warnings: list[RunWarning] = Field(default_factory=list)

    model_config = ConfigDict(extra="forbid", frozen=True)


class NewsProviderCapabilities(BaseModel):
    provider: str = Field(min_length=1)
    supports_ticker_news: bool = False
    supports_keyword_search: bool = False
    supports_industry_query: bool = False
    uses_query_text: bool = False
    requires_api_key: bool = False

    model_config = ConfigDict(extra="forbid", frozen=True)

    @field_validator("provider")
    @classmethod
    def strip_provider(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("provider must not be blank")
        return stripped


def provider_supports_request(
    capabilities: NewsProviderCapabilities,
    request: NewsSearchRequest,
) -> bool:
    """Return whether a provider can make a meaningful retrieval attempt."""

    if request.tickers and capabilities.supports_ticker_news:
        return True
    if request.tickers and capabilities.supports_keyword_search:
        return True
    if not request.tickers and capabilities.supports_industry_query:
        return True
    if not request.tickers and capabilities.supports_keyword_search:
        return True
    return False


@runtime_checkable
class NewsAdapter(Protocol):
    @property
    def capabilities(self) -> NewsProviderCapabilities:
        """Describe retrieval modes supported by this adapter."""

    async def search(self, request: NewsSearchRequest) -> NewsSearchResult:
        """Return source-shaped news items for the request."""
