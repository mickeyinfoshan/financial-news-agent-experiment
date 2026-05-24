from pydantic import ValidationError

from financial_news_agent.agent import (
    AgentAction,
    AgentActionType,
    AgentObservation,
    AgentTrace,
    AnswerMode,
    ResearchDecision,
    ResearchDecisionAction,
    ResearchState,
    StopReason,
)


def test_agent_trace_requires_observations_to_reference_actions() -> None:
    action = AgentAction(
        action_id="act_001",
        action_type=AgentActionType.CREATE_PLAN,
        reason="create a plan",
    )
    observation = AgentObservation(
        observation_id="obs_001",
        action_id=action.action_id,
        summary="plan created",
    )

    trace = AgentTrace(
        actions=[action],
        observations=[observation],
        stop_reason=StopReason.COMPLETED,
    )

    assert trace.actions[0].action_type == AgentActionType.CREATE_PLAN
    assert trace.observations[0].action_id == "act_001"
    assert trace.stop_reason == StopReason.COMPLETED


def test_agent_trace_rejects_missing_action_reference() -> None:
    observation = AgentObservation(
        observation_id="obs_001",
        action_id="act_missing",
        summary="orphan observation",
    )

    try:
        AgentTrace(observations=[observation])
    except ValidationError as error:
        assert "observations reference missing actions" in str(error)
    else:
        raise AssertionError("expected validation error")


def test_research_state_serializes_minimal_agent_state() -> None:
    state = ResearchState(
        run_id="run_001",
        question="What happened to Nvidia?",
        evidence_ids=["ev_001_news"],
        warning_codes=["source_gap"],
        stop_reason=StopReason.INSUFFICIENT_EVIDENCE,
    )

    payload = state.model_dump(mode="json")

    assert payload["run_id"] == "run_001"
    assert payload["evidence_ids"] == ["ev_001_news"]
    assert payload["stop_reason"] == "insufficient_evidence"


def test_research_decision_serializes_next_action_contract() -> None:
    decision = ResearchDecision(
        action=ResearchDecisionAction.SEARCH_MORE,
        answer_mode=AnswerMode.PARTIAL,
        rationale="Evidence is too narrow for a completed answer.",
        evidence_gap_reason="narrow_evidence_window",
        follow_up_queries=["Nvidia last 30 days earnings AI demand"],
        representative_entities=["Nvidia"],
        representative_tickers=["nvda"],
        confidence=0.4,
        metadata={"attempt": 1},
    )

    payload = decision.model_dump(mode="json")

    assert payload["action"] == "search_more"
    assert payload["answer_mode"] == "partial"
    assert payload["evidence_gap_reason"] == "narrow_evidence_window"
    assert payload["follow_up_queries"] == ["Nvidia last 30 days earnings AI demand"]
    assert payload["representative_tickers"] == ["NVDA"]
    assert payload["confidence"] == 0.4
