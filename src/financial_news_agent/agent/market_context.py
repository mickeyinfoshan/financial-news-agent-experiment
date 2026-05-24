"""Market-context helpers for same-day price-move questions."""

from __future__ import annotations

from datetime import datetime

from financial_news_agent.adapters.news import NewsSearchRequest
from financial_news_agent.planning import QuestionPlan

MARKET_MOVE_TERMS = (
    "fall",
    "fell",
    "drop",
    "dropped",
    "down",
    "gain",
    "gained",
    "loss",
    "lost",
    "move",
    "moved",
    "rally",
    "reaction",
    "stock",
)


def requires_same_day_market_context(
    plan: QuestionPlan,
    search_request: NewsSearchRequest,
) -> bool:
    if not plan.needs_market_data:
        return False
    if plan.days > 1 and not _is_same_day_window(search_request):
        return False
    return any(term in plan.search_query.lower() for term in MARKET_MOVE_TERMS)


def requested_market_date(search_request: NewsSearchRequest) -> str | None:
    if search_request.end_datetime is None:
        return None
    return search_request.end_datetime.date().isoformat()


def is_weekend_market_date(search_request: NewsSearchRequest) -> bool:
    if search_request.end_datetime is None:
        return False
    return search_request.end_datetime.weekday() >= 5


def market_context_subject(plan: QuestionPlan) -> str:
    if plan.tickers:
        return ", ".join(plan.tickers)
    return plan.entity_name


def _is_same_day_window(search_request: NewsSearchRequest) -> bool:
    start = search_request.start_datetime
    end = search_request.end_datetime
    if start is None or end is None:
        return False
    return _total_days(start, end) <= 1


def _total_days(start: datetime, end: datetime) -> float:
    return max((end - start).total_seconds() / 86400, 0)
