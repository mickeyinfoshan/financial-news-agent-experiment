from pydantic import ValidationError

from financial_news_agent.agent import (
    AgentAction,
    AgentActionType,
    AgentObservation,
    AgentTrace,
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
