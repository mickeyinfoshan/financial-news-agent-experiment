"""Fixture-backed market-data adapter for deterministic context."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from financial_news_agent.adapters.market_data.base import MarketDataRequest, MarketDataResult
from financial_news_agent.models import RunWarning, SourceItem, SourceType


class FixtureMarketDataClient:
    """Load synthetic price/volume context from a JSON fixture."""

    def __init__(self, fixture_path: Path | str, *, stale_after_days: int = 3) -> None:
        self.fixture_path = Path(fixture_path)
        self.stale_after = timedelta(days=stale_after_days)
        self._payload: dict[str, Any] | None = None

    async def snapshot(self, request: MarketDataRequest) -> MarketDataResult:
        payload = self._load_payload()
        provider = payload.get("provider", "fixture-market-data")
        retrieved_at = payload.get("retrieved_at") or datetime.now(UTC).isoformat()
        warnings: list[RunWarning] = []
        items: list[SourceItem] = []

        for raw_item in payload.get("items", []):
            if not self._matches_request(raw_item, request):
                continue
            items.append(
                self._source_item_from_payload(
                    raw_item,
                    provider=provider,
                    retrieved_at=retrieved_at,
                )
            )

        if not items:
            warnings.append(
                RunWarning(
                    code="market_data_empty_results",
                    message="Fixture market data had no matching price/volume context.",
                    provider=provider,
                    retryable=False,
                    metadata={"ticker": request.ticker},
                )
            )
        else:
            newest = max(item.published_at or item.retrieved_at for item in items)
            if newest < request.end_datetime - self.stale_after:
                warnings.append(
                    RunWarning(
                        code="market_data_stale_results",
                        message="Fixture market data is older than the freshness window.",
                        provider=provider,
                        retryable=False,
                        metadata={
                            "newest_published_at": newest.isoformat(),
                            "end_datetime": request.end_datetime.isoformat(),
                            "stale_after_days": self.stale_after.days,
                        },
                    )
                )

        return MarketDataResult(items=items, warnings=warnings)

    def _load_payload(self) -> dict[str, Any]:
        if self._payload is not None:
            return self._payload
        with self.fixture_path.open(encoding="utf-8") as fixture_file:
            self._payload = json.load(fixture_file)
        return self._payload

    @staticmethod
    def _matches_request(raw_item: dict[str, Any], request: MarketDataRequest) -> bool:
        ticker = str(raw_item.get("ticker", "")).strip().upper()
        if ticker != request.ticker:
            return False
        start_datetime = _parse_datetime(raw_item["start_datetime"])
        end_datetime = _parse_datetime(raw_item["end_datetime"])
        return start_datetime <= request.end_datetime and end_datetime >= request.start_datetime

    @staticmethod
    def _source_item_from_payload(
        raw_item: dict[str, Any],
        *,
        provider: str,
        retrieved_at: str,
    ) -> SourceItem:
        ticker = raw_item["ticker"].strip().upper()
        start_datetime = _parse_datetime(raw_item["start_datetime"])
        end_datetime = _parse_datetime(raw_item["end_datetime"])
        currency = raw_item.get("currency", "USD")
        start_price = float(raw_item["start_price"])
        end_price = float(raw_item["end_price"])
        return_percent = float(raw_item["return_percent"])
        average_volume = int(raw_item["average_volume"])
        excerpt = (
            f"Synthetic fixture market data: {ticker} moved {return_percent:+.1f}% "
            f"from {start_price:.2f} {currency} to {end_price:.2f} {currency} "
            "over the request window; average daily volume was "
            f"{average_volume:,} shares."
        )
        metadata = {
            **dict(raw_item.get("metadata", {})),
            "symbols": [ticker],
            "start_datetime": start_datetime.isoformat(),
            "end_datetime": end_datetime.isoformat(),
            "start_price": start_price,
            "end_price": end_price,
            "return_percent": return_percent,
            "average_volume": average_volume,
            "currency": currency,
        }
        return SourceItem(
            source_id=raw_item["source_id"],
            source_type=SourceType.MARKET_DATA,
            provider=provider,
            title=f"{ticker} price and volume context",
            url=None,
            published_at=end_datetime,
            retrieved_at=retrieved_at,
            excerpt=excerpt,
            raw_payload=raw_item,
            metadata=metadata,
        )


def _parse_datetime(value: str) -> datetime:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed
