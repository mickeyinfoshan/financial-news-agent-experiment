"""Shared planning protocol."""

from __future__ import annotations

from datetime import datetime
from typing import Protocol, runtime_checkable

from financial_news_agent.planning.models import QuestionPlan


@runtime_checkable
class QuestionPlanner(Protocol):
    async def plan(self, question: str, *, as_of: datetime) -> QuestionPlan:
        """Return the minimal executable plan for a user question."""
