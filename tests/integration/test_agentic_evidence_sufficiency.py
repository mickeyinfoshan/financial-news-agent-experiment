from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.agent import AgentActionType, StopReason
from financial_news_agent.config import AgentConfig
from financial_news_agent.models import AgentStatus
from financial_news_agent.pipeline import run_financial_news_answer
from financial_news_agent.planning import TransitionalQuestionPlanner

FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "news" / "nvidia_recent.json"
AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def action_types(result) -> list[str]:
    return [
        action["action_type"]
        for action in result.metadata["agent_trace"]["actions"]
    ]


def warning_codes(result) -> set[str]:
    return {warning.code for warning in result.warnings}


def test_insufficient_evidence_triggers_search_more_before_limited() -> None:
    result = run_financial_news_answer(
        "What is the hidden reason this obscure microcap will double?",
        AgentConfig(answer_generator="template", news_fixture_path=FIXTURE_PATH),
        planner=TransitionalQuestionPlanner(),
        as_of=AS_OF,
    )

    trace = result.metadata["agent_trace"]

    assert result.status == AgentStatus.LIMITED
    assert AgentActionType.SEARCH_MORE.value in action_types(result)
    assert trace["stop_reason"] == StopReason.INSUFFICIENT_EVIDENCE.value
    assert "evidence_search_more" in warning_codes(result)
    assert "insufficient_evidence" in warning_codes(result)


def test_completed_answer_requires_sufficient_evidence_decision() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(answer_generator="template", news_fixture_path=FIXTURE_PATH),
        planner=TransitionalQuestionPlanner(),
        as_of=AS_OF,
    )

    observations = result.metadata["agent_trace"]["observations"]
    evidence_evaluations = [
        observation
        for observation in observations
        if observation["summary"].startswith("Evidence is sufficient")
    ]

    assert result.status == AgentStatus.COMPLETED
    assert evidence_evaluations
    assert evidence_evaluations[-1]["metadata"]["evidence_action"] == "sufficient"
