"""Research-decision policy contracts for the bounded agent loop."""

from __future__ import annotations

from typing import Protocol

from financial_news_agent.agent.evaluation import (
    AnswerEvaluationAction,
    AnswerEvaluationDecision,
)
from financial_news_agent.agent.models import (
    AnswerMode,
    ResearchDecision,
    ResearchDecisionAction,
)
from financial_news_agent.agent.sufficiency import (
    EvidenceSufficiencyDecision,
    SufficiencyAction,
)


class ResearchDecisionPolicy(Protocol):
    """Map observed evidence or answer state into the next research action."""

    def decide_after_evidence(
        self,
        decision: EvidenceSufficiencyDecision,
    ) -> ResearchDecision:
        """Choose the next action after evidence sufficiency evaluation."""

    def decide_after_answer(
        self,
        decision: AnswerEvaluationDecision,
    ) -> ResearchDecision:
        """Choose the next action after answer quality evaluation."""


class DeterministicResearchDecisionPolicy:
    """Deterministic bridge from existing policies into a research decision."""

    def decide_after_evidence(
        self,
        decision: EvidenceSufficiencyDecision,
    ) -> ResearchDecision:
        gap_reason = _metadata_text(decision.metadata, "gap_reason")
        if decision.action == SufficiencyAction.SUFFICIENT:
            return ResearchDecision(
                action=ResearchDecisionAction.GENERATE_ANSWER,
                answer_mode=AnswerMode.COMPLETED,
                rationale=decision.reason,
                evidence_gap_reason=gap_reason,
                confidence=0.75,
                metadata=dict(decision.metadata),
            )
        if decision.action == SufficiencyAction.SEARCH_MORE:
            return ResearchDecision(
                action=ResearchDecisionAction.SEARCH_MORE,
                answer_mode=AnswerMode.PARTIAL,
                rationale=decision.reason,
                evidence_gap_reason=gap_reason,
                follow_up_queries=list(decision.suggested_queries),
                confidence=0.4,
                metadata=dict(decision.metadata),
            )
        if decision.action == SufficiencyAction.PARTIAL:
            return ResearchDecision(
                action=ResearchDecisionAction.RETURN_LIMITED,
                answer_mode=AnswerMode.PARTIAL,
                rationale=decision.reason,
                evidence_gap_reason=gap_reason,
                follow_up_queries=list(decision.suggested_queries),
                confidence=0.55,
                metadata=dict(decision.metadata),
            )
        return ResearchDecision(
            action=ResearchDecisionAction.RETURN_LIMITED,
            answer_mode=AnswerMode.LIMITED,
            rationale=decision.reason,
            evidence_gap_reason=gap_reason,
            follow_up_queries=list(decision.suggested_queries),
            confidence=0.25,
            metadata=dict(decision.metadata),
        )

    def decide_after_answer(
        self,
        decision: AnswerEvaluationDecision,
    ) -> ResearchDecision:
        if decision.action == AnswerEvaluationAction.PASS:
            return ResearchDecision(
                action=ResearchDecisionAction.STOP_COMPLETED,
                answer_mode=AnswerMode.COMPLETED,
                rationale=decision.reason,
                confidence=0.8,
                metadata={"failed_checks": list(decision.failed_checks)},
            )
        if decision.action == AnswerEvaluationAction.SEARCH_MORE:
            return ResearchDecision(
                action=ResearchDecisionAction.SEARCH_MORE,
                answer_mode=AnswerMode.PARTIAL,
                rationale=decision.reason,
                follow_up_queries=list(decision.suggested_queries),
                confidence=0.4,
                metadata={"failed_checks": list(decision.failed_checks)},
            )
        if decision.action in {
            AnswerEvaluationAction.FIX,
            AnswerEvaluationAction.REDO,
        }:
            return ResearchDecision(
                action=ResearchDecisionAction.REPAIR_ANSWER,
                answer_mode=AnswerMode.COMPLETED,
                rationale=decision.reason,
                follow_up_queries=list(decision.suggested_queries),
                confidence=0.55,
                metadata={
                    "failed_checks": list(decision.failed_checks),
                    "repair_instructions": list(decision.repair_instructions),
                },
            )
        return ResearchDecision(
            action=ResearchDecisionAction.RETURN_LIMITED,
            answer_mode=AnswerMode.LIMITED,
            rationale=decision.reason,
            follow_up_queries=list(decision.suggested_queries),
            confidence=0.3,
            metadata={"failed_checks": list(decision.failed_checks)},
        )


def _metadata_text(metadata: dict[str, object], key: str) -> str | None:
    value = metadata.get(key)
    return value if isinstance(value, str) and value.strip() else None
