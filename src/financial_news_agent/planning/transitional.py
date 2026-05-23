"""Temporary planner preserving pre-LLM behavior during boundary migration."""

from __future__ import annotations

import re
from datetime import datetime

from financial_news_agent.planning.models import QuestionPlan

INVESTMENT_ADVICE_REQUEST_PATTERNS = (
    re.compile(r"\bshould\s+i\s+(buy|sell|hold|short)\b", re.IGNORECASE),
    re.compile(r"\b(buy|sell|hold)\s+recommendation\b", re.IGNORECASE),
    re.compile(r"\bwill\s+.+\s+double\b", re.IGNORECASE),
    re.compile(r"\bprice\s+target\b", re.IGNORECASE),
)


class TransitionalQuestionPlanner:
    """Preserve the old hard-coded planning behavior until LLM planning is wired."""

    async def plan(self, question: str, *, as_of: datetime) -> QuestionPlan:
        return plan_question_transitionally(question, as_of=as_of)


def plan_question_transitionally(question: str, *, as_of: datetime) -> QuestionPlan:
    del as_of

    stripped_question = question.strip()
    if not stripped_question:
        raise ValueError("question must not be blank")

    tickers: list[str] = []
    entity_name = "the requested company or industry"
    lower_question = stripped_question.lower()
    if "nvidia" in lower_question or "nvda" in lower_question:
        tickers = ["NVDA"]
        entity_name = "Nvidia"

    days = 1 if "today" in lower_question else 30
    minimum_evidence_count = 1 if days == 1 else 3
    requires_investment_advice_guard = any(
        pattern.search(stripped_question) for pattern in INVESTMENT_ADVICE_REQUEST_PATTERNS
    )

    return QuestionPlan(
        entity_name=entity_name,
        tickers=tickers,
        search_query=stripped_question,
        days=days,
        minimum_evidence_count=minimum_evidence_count,
        needs_market_data=bool(tickers),
        requires_investment_advice_guard=requires_investment_advice_guard,
    )
