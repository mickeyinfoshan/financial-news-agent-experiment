from financial_news_agent.evaluation.checks import (
    completed_answer_has_storyline_and_impact,
)
from financial_news_agent.models import AgentResult, AgentStatus


def test_completed_answer_requires_storyline_impact_and_caution() -> None:
    result = AgentResult(
        run_id="run-1",
        question="What happened?",
        status=AgentStatus.COMPLETED,
        final_answer=(
            "Nvidia announced a supply update. "
            "This is not a buy/sell/hold recommendation."
        ),
    )

    check = completed_answer_has_storyline_and_impact(result)

    assert check.passed is False
    assert check.name == "completed_answer_has_storyline_and_impact"
    assert "storyline" in check.message
    assert "future-impact analysis" in check.message


def test_completed_answer_with_storyline_impact_and_caution_passes() -> None:
    result = AgentResult(
        run_id="run-1",
        question="What happened?",
        status=AgentStatus.COMPLETED,
        final_answer=(
            "Storyline: the cited evidence links supply and demand. "
            "Potential impact: those factors could affect the outlook, but the "
            "analysis is uncertain. This is not a buy/sell/hold recommendation."
        ),
    )

    assert completed_answer_has_storyline_and_impact(result).passed is True


def test_limited_answer_bypasses_storyline_impact_requirement() -> None:
    result = AgentResult(
        run_id="run-1",
        question="What happened?",
        status=AgentStatus.LIMITED,
        final_answer="Limited answer: not enough evidence.",
    )

    assert completed_answer_has_storyline_and_impact(result).passed is True
