"""Minimal question-planning models."""

from __future__ import annotations

from dataclasses import dataclass, field

from financial_news_agent.models import RunWarning


@dataclass(frozen=True)
class QuestionPlan:
    entity_name: str
    tickers: list[str]
    search_query: str
    days: int
    minimum_evidence_count: int
    needs_market_data: bool
    requires_investment_advice_guard: bool
    planning_warnings: list[RunWarning] = field(default_factory=list)
