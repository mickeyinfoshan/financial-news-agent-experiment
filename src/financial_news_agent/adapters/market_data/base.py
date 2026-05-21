"""Shared contracts for minimal market-data context."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from financial_news_agent.models import RunWarning, SourceItem


class MarketDataRequest(BaseModel):
    ticker: str = Field(min_length=1)
    start_datetime: datetime
    end_datetime: datetime

    model_config = ConfigDict(extra="forbid", frozen=True)

    @field_validator("ticker")
    @classmethod
    def normalize_ticker(cls, value: str) -> str:
        stripped = value.strip().upper()
        if not stripped:
            raise ValueError("ticker must not be blank")
        return stripped

    @field_validator("start_datetime", "end_datetime")
    @classmethod
    def ensure_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is not None:
            return value
        return value.replace(tzinfo=UTC)

    @model_validator(mode="after")
    def validate_window(self) -> MarketDataRequest:
        if self.start_datetime > self.end_datetime:
            raise ValueError("start_datetime must be before end_datetime")
        return self


class MarketDataResult(BaseModel):
    items: list[SourceItem] = Field(default_factory=list)
    warnings: list[RunWarning] = Field(default_factory=list)

    model_config = ConfigDict(extra="forbid", frozen=True)


@runtime_checkable
class MarketDataClient(Protocol):
    async def snapshot(self, request: MarketDataRequest) -> MarketDataResult:
        """Return market-data source items for a request window."""
