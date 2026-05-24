from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.agent import AgentActionType, StopReason
from financial_news_agent.config import AgentConfig
from financial_news_agent.models import AgentStatus
from financial_news_agent.pipeline import run_financial_news_answer
from financial_news_agent.planning import TransitionalQuestionPlanner

FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "news" / "nvidia_recent.json"
AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def fixture_config() -> AgentConfig:
    return AgentConfig(answer_generator="template", news_fixture_path=FIXTURE_PATH)


def fixture_planner() -> TransitionalQuestionPlanner:
    return TransitionalQuestionPlanner()


def action_types(result) -> list[str]:
    return [
        action["action_type"]
        for action in result.metadata["agent_trace"]["actions"]
    ]


def test_completed_fixture_run_records_agent_action_trace() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        fixture_config(),
        planner=fixture_planner(),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.COMPLETED
    assert action_types(result) == [
        AgentActionType.CREATE_PLAN.value,
        AgentActionType.SEARCH_NEWS.value,
        AgentActionType.FETCH_MARKET_DATA.value,
        AgentActionType.EVALUATE_EVIDENCE.value,
        AgentActionType.GENERATE_ANSWER.value,
        AgentActionType.EVALUATE_ANSWER.value,
        AgentActionType.STOP_COMPLETED.value,
    ]
    assert result.metadata["agent_trace"]["stop_reason"] == StopReason.COMPLETED.value
    assert result.metadata["agent_trace"]["observations"][1]["evidence_ids"]


def test_insufficient_fixture_run_records_limited_stop_reason() -> None:
    result = run_financial_news_answer(
        "What is the hidden reason this obscure microcap will double?",
        fixture_config(),
        planner=fixture_planner(),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.LIMITED
    assert action_types(result) == [
        AgentActionType.CREATE_PLAN.value,
        AgentActionType.SEARCH_NEWS.value,
        AgentActionType.EVALUATE_EVIDENCE.value,
        AgentActionType.SEARCH_MORE.value,
        AgentActionType.EVALUATE_EVIDENCE.value,
        AgentActionType.SEARCH_MORE.value,
        AgentActionType.EVALUATE_EVIDENCE.value,
        AgentActionType.RETURN_LIMITED.value,
    ]
    assert (
        result.metadata["agent_trace"]["stop_reason"]
        == StopReason.INSUFFICIENT_EVIDENCE.value
    )
