from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.agent import AgentActionType, StopReason
from financial_news_agent.answering import LLMAnswerGenerator
from financial_news_agent.config import AgentConfig
from financial_news_agent.llm import FakeLLMClient
from financial_news_agent.models import AgentStatus
from financial_news_agent.pipeline import run_financial_news_answer
from financial_news_agent.planning import LLMQuestionPlanner, TransitionalQuestionPlanner

FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "news" / "nvidia_recent.json"
AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def action_types(result) -> list[str]:
    return [
        action["action_type"]
        for action in result.metadata["agent_trace"]["actions"]
    ]


def test_evaluation_fix_action_repairs_answer_and_stops_completed() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(answer_generator="template", news_fixture_path=FIXTURE_PATH),
        planner=LLMQuestionPlanner(FakeLLMClient("planner_company_nvidia")),
        answer_generator=LLMAnswerGenerator(FakeLLMClient("missing_safety_caveat")),
        as_of=AS_OF,
    )

    trace = result.metadata["agent_trace"]

    assert result.status == AgentStatus.COMPLETED
    assert AgentActionType.REPAIR_ANSWER.value in action_types(result)
    assert trace["repair_count"] == 1
    assert trace["stop_reason"] == StopReason.COMPLETED.value
    assert "not a buy/sell/hold recommendation" in result.final_answer


def test_evaluation_search_more_action_is_executed_for_limited_evidence_path() -> None:
    result = run_financial_news_answer(
        "What is the hidden reason this obscure microcap will double?",
        AgentConfig(answer_generator="template", news_fixture_path=FIXTURE_PATH),
        planner=TransitionalQuestionPlanner(),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.LIMITED
    assert AgentActionType.SEARCH_MORE.value in action_types(result)
