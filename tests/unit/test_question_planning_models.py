import asyncio
from datetime import UTC, datetime

from financial_news_agent.planning import QuestionPlan, TransitionalQuestionPlanner

AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def test_transitional_question_planner_preserves_nvidia_plan() -> None:
    plan = asyncio.run(async_plan("What happened to Nvidia over the last month?"))

    assert plan.entity_name == "Nvidia"
    assert plan.tickers == ["NVDA"]
    assert plan.search_query == "What happened to Nvidia over the last month?"
    assert plan.days == 30
    assert plan.minimum_evidence_count == 3
    assert plan.needs_market_data is True
    assert plan.requires_investment_advice_guard is False


def test_transitional_question_planner_flags_investment_advice() -> None:
    plan = asyncio.run(async_plan("Should I buy Nvidia now?"))

    assert plan.requires_investment_advice_guard is True


async def async_plan(question: str) -> QuestionPlan:
    return await TransitionalQuestionPlanner().plan(question, as_of=AS_OF)
