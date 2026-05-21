"""Answer generation contracts."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from financial_news_agent.models import AgentResult, EvidenceItem, RunWarning


@dataclass(frozen=True)
class AnswerGenerationContext:
    run_id: str
    question: str
    evidence: list[EvidenceItem]
    entity_name: str
    tickers: list[str]
    minimum_evidence_count: int
    warnings: list[RunWarning]
    plan_metadata: dict[str, Any] = field(default_factory=dict)


class AnswerGenerator(Protocol):
    def generate_answer(self, context: AnswerGenerationContext) -> AgentResult:
        """Generate an auditable answer for a prepared context."""
