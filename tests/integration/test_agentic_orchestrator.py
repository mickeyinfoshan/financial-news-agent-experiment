from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.agent import AgentActionType, ResearchState, StopReason
from financial_news_agent.agent.models import AgentAction, AgentTrace
from financial_news_agent.agent.orchestrator import choose_next_action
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


def action(action_type: AgentActionType) -> AgentAction:
    return AgentAction(
        action_id=f"act_{action_type.value}",
        action_type=action_type,
        reason=f"{action_type.value} reason",
    )


def state_with_actions(
    actions: list[AgentActionType],
    *,
    plan: dict | None = None,
    evaluation_result: dict | None = None,
    stop_reason: StopReason | None = None,
) -> ResearchState:
    return ResearchState(
        run_id="run_test",
        question="What happened to Nvidia?",
        plan=plan,
        action_trace=AgentTrace(actions=[action(item) for item in actions]),
        evaluation_result=evaluation_result,
        stop_reason=stop_reason,
    )


def test_choose_next_action_starts_with_create_plan() -> None:
    assert choose_next_action(state_with_actions([])) == AgentActionType.CREATE_PLAN


def test_choose_next_action_generates_after_passed_evidence_evaluation() -> None:
    plan = {
        "needs_market_data": False,
        "requires_investment_advice_guard": False,
    }
    state = state_with_actions(
        [
            AgentActionType.CREATE_PLAN,
            AgentActionType.SEARCH_NEWS,
            AgentActionType.EVALUATE_EVIDENCE,
        ],
        plan=plan,
        evaluation_result={"evidence_action": "pass"},
    )

    assert choose_next_action(state) == AgentActionType.GENERATE_ANSWER


def test_choose_next_action_returns_limited_for_terminal_stop_reason() -> None:
    state = state_with_actions(
        [AgentActionType.CREATE_PLAN],
        stop_reason=StopReason.PLANNING_FAILED,
    )

    assert choose_next_action(state) == AgentActionType.RETURN_LIMITED


def test_public_runtime_executes_through_bounded_orchestrator() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        fixture_config(),
        planner=fixture_planner(),
        as_of=AS_OF,
    )

    trace = result.metadata["agent_trace"]

    assert result.status == AgentStatus.COMPLETED
    assert trace["stop_reason"] == StopReason.COMPLETED.value
    assert trace["actions"][0]["action_type"] == AgentActionType.CREATE_PLAN.value
    assert trace["actions"][-1]["action_type"] == AgentActionType.STOP_COMPLETED.value
    assert len(trace["actions"]) <= 12
