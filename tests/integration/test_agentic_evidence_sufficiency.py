from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.agent import AgentActionType, StopReason
from financial_news_agent.config import AgentConfig
from financial_news_agent.llm import FakeLLMClient
from financial_news_agent.models import AgentStatus
from financial_news_agent.pipeline import run_financial_news_answer
from financial_news_agent.planning import LLMQuestionPlanner, TransitionalQuestionPlanner

FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "news" / "nvidia_recent.json"
TESLA_FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "news" / "tesla_today.json"
AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def action_types(result) -> list[str]:
    return [
        action["action_type"]
        for action in result.metadata["agent_trace"]["actions"]
    ]


def warning_codes(result) -> set[str]:
    return {warning.code for warning in result.warnings}


def search_more_action(result) -> dict:
    return next(
        action
        for action in result.metadata["agent_trace"]["actions"]
        if action["action_type"] == AgentActionType.SEARCH_MORE.value
    )


def search_more_actions(result) -> list[dict]:
    return [
        action
        for action in result.metadata["agent_trace"]["actions"]
        if action["action_type"] == AgentActionType.SEARCH_MORE.value
    ]


def search_more_observation(result) -> dict:
    action = search_more_action(result)
    return next(
        observation
        for observation in result.metadata["agent_trace"]["observations"]
        if observation["action_id"] == action["action_id"]
    )


def final_evidence_evaluation_observation(result) -> dict:
    observations = [
        observation
        for observation in result.metadata["agent_trace"]["observations"]
        if observation["summary"].startswith("Evidence ")
    ]
    return observations[-1]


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
    assert result.metadata["limited_route"] == "hard_limited"
    assert "What I found:" not in result.final_answer
    action = search_more_action(result)
    observation = search_more_observation(result)
    actions = search_more_actions(result)
    assert len(actions) == 2
    assert action["metadata"]["gap_reason"] == "low_evidence_count"
    assert action["metadata"]["follow_up_query"] != "obscure microcap hidden reason double"
    assert len(action["metadata"]["follow_up_queries"]) > 1
    assert action["metadata"]["follow_up_query_index"] == 0
    assert actions[1]["metadata"]["follow_up_query_index"] == 1
    assert actions[1]["metadata"]["follow_up_query"] != action["metadata"]["follow_up_query"]
    assert action["metadata"]["follow_up_query"] in (
        actions[1]["metadata"]["attempted_follow_up_queries"]
    )
    assert (
        action["metadata"]["original_query"]
        == "What is the hidden reason this obscure microcap will double?"
    )
    assert action["metadata"]["alternate_query"] == action["metadata"]["follow_up_query"]
    assert action["metadata"]["repair_reason"] == "low_evidence_count"
    assert observation["metadata"]["gap_reason"] == "low_evidence_count"
    assert observation["metadata"]["follow_up_query"] == action["metadata"]["follow_up_query"]
    assert observation["metadata"]["alternate_query"] == action["metadata"]["alternate_query"]


def test_narrow_evidence_limited_answer_includes_partial_findings() -> None:
    result = run_financial_news_answer(
        "What explains Tesla over the last month?",
        AgentConfig(answer_generator="template", news_fixture_path=TESLA_FIXTURE_PATH),
        planner=LLMQuestionPlanner(FakeLLMClient("planner_narrow_tesla_month")),
        as_of=AS_OF,
    )

    trace = result.metadata["agent_trace"]

    assert result.status == AgentStatus.LIMITED
    assert AgentActionType.SEARCH_MORE.value in action_types(result)
    assert trace["stop_reason"] == StopReason.INSUFFICIENT_EVIDENCE.value
    assert result.metadata["limited_route"] == "partial_findings"
    assert result.metadata["partial_finding_count"] == 2
    assert "Bottom line:" in result.final_answer
    assert "What remains unresolved and self-evaluation:" in result.final_answer
    assert "delivery commentary" in result.final_answer
    assert "electric vehicle pricing concerns" in result.final_answer
    assert result.citations
    assert {citation.evidence_id for citation in result.citations}.issubset(
        {item.evidence_id for item in result.evidence}
    )
    action = search_more_action(result)
    observation = search_more_observation(result)
    actions = search_more_actions(result)
    assert len(actions) == 2
    assert action["metadata"]["gap_reason"] == "narrow_evidence_window"
    assert "after:2026-04-21 before:2026-05-06" in action["metadata"]["follow_up_query"]
    assert len(action["metadata"]["follow_up_queries"]) > 1
    assert action["metadata"]["follow_up_query_index"] == 0
    assert actions[1]["metadata"]["follow_up_query_index"] == 1
    assert actions[1]["metadata"]["follow_up_query"] != action["metadata"]["follow_up_query"]
    assert action["metadata"]["follow_up_query"] != "Tesla monthly financial news"
    assert action["metadata"]["original_query"] == "Tesla monthly financial news"
    assert action["metadata"]["alternate_query"] == action["metadata"]["follow_up_query"]
    assert action["metadata"]["repair_reason"] == "narrow_evidence_window"
    assert observation["metadata"]["gap_reason"] == "narrow_evidence_window"
    evidence_observation = final_evidence_evaluation_observation(result)
    assert evidence_observation["metadata"]["answerability"] == "partial"
    assert "concentrated" in evidence_observation["metadata"]["coverage_caveat"]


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
