from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from financial_news_agent.models import (
    AgentResult,
    AgentStatus,
    AnswerClaim,
    Citation,
    ClaimType,
    EvidenceItem,
    SourceItem,
    SupportLevel,
)


def test_evidence_can_be_created_from_source_item() -> None:
    source = SourceItem(
        source_id="source-1",
        provider="fixture",
        title="Nvidia supply update",
        published_at=datetime(2026, 5, 18, 13, tzinfo=UTC),
        retrieved_at=datetime(2026, 5, 21, tzinfo=UTC),
        excerpt="Nvidia described supply availability for a new accelerator.",
        raw_payload={"id": "source-1", "headline": "Nvidia supply update"},
        metadata={"symbols": ["NVDA"]},
    )

    evidence = EvidenceItem.from_source(source, run_id="run-1")

    assert evidence.evidence_id == "ev_source-1"
    assert evidence.provider == "fixture"
    assert evidence.raw_payload_hash
    assert evidence.metadata["symbols"] == ["NVDA"]


def test_fact_claim_requires_evidence() -> None:
    with pytest.raises(ValidationError):
        AnswerClaim(
            claim_id="claim-1",
            claim_text="Nvidia announced supply updates.",
            claim_type=ClaimType.FACT,
            evidence_ids=[],
            confidence=0.8,
        )


def test_agent_result_rejects_broken_citation_links() -> None:
    source = SourceItem(
        source_id="source-1",
        provider="fixture",
        title="Nvidia supply update",
        retrieved_at=datetime(2026, 5, 21, tzinfo=UTC),
        excerpt="Nvidia described supply availability for a new accelerator.",
        raw_payload={"id": "source-1"},
    )
    evidence = EvidenceItem.from_source(source, run_id="run-1")
    claim = AnswerClaim(
        claim_id="claim-1",
        claim_text="Nvidia announced supply updates.",
        claim_type=ClaimType.FACT,
        evidence_ids=[evidence.evidence_id],
        confidence=0.8,
    )

    with pytest.raises(ValidationError):
        AgentResult(
            run_id="run-1",
            question="What happened to Nvidia?",
            status=AgentStatus.COMPLETED,
            final_answer="Nvidia announced supply updates.",
            evidence=[evidence],
            claims=[claim],
            citations=[
                Citation(
                    citation_id="citation-1",
                    claim_id=claim.claim_id,
                    evidence_id="missing-evidence",
                    support_level=SupportLevel.DIRECT,
                )
            ],
        )
