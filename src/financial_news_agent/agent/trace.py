"""Helpers for building serialization-safe agent action traces."""

from __future__ import annotations

from typing import Any

from financial_news_agent.agent.models import (
    AgentAction,
    AgentActionType,
    AgentObservation,
    AgentTrace,
    StopReason,
)
from financial_news_agent.models import EvidenceItem, RunWarning


class AgentTraceBuilder:
    """Small mutable builder that emits immutable trace models."""

    def __init__(self) -> None:
        self._actions: list[AgentAction] = []
        self._observations: list[AgentObservation] = []
        self._stop_reason: StopReason | None = None
        self._repair_count = 0

    def record_action(
        self,
        action_type: AgentActionType,
        reason: str,
        *,
        metadata: dict[str, Any] | None = None,
    ) -> AgentAction:
        action = AgentAction(
            action_id=f"act_{len(self._actions) + 1:03d}",
            action_type=action_type,
            reason=reason,
            metadata=metadata or {},
        )
        self._actions.append(action)
        return action

    def record_observation(
        self,
        action: AgentAction,
        summary: str,
        *,
        evidence: list[EvidenceItem] | None = None,
        warnings: list[RunWarning] | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AgentObservation:
        observation = AgentObservation(
            observation_id=f"obs_{len(self._observations) + 1:03d}",
            action_id=action.action_id,
            summary=summary,
            evidence_ids=sorted({item.evidence_id for item in evidence or []}),
            warning_codes=sorted({warning.code for warning in warnings or []}),
            metadata=metadata or {},
        )
        self._observations.append(observation)
        return observation

    def increment_repair_count(self) -> None:
        self._repair_count += 1

    def set_stop_reason(self, stop_reason: StopReason) -> None:
        self._stop_reason = stop_reason

    def build(self) -> AgentTrace:
        return AgentTrace(
            actions=list(self._actions),
            observations=list(self._observations),
            stop_reason=self._stop_reason,
            repair_count=self._repair_count,
        )


def metadata_with_agent_trace(
    metadata: dict[str, Any] | None,
    trace: AgentTrace | AgentTraceBuilder,
) -> dict[str, Any]:
    built_trace = trace.build() if isinstance(trace, AgentTraceBuilder) else trace
    return {
        **(metadata or {}),
        "agent_trace": built_trace.model_dump(mode="json"),
    }
