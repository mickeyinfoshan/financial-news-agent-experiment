"""Deterministic answer construction for the offline proof slice."""

from __future__ import annotations

from dataclasses import dataclass

from financial_news_agent.models import (
    AgentResult,
    AgentStatus,
    AnswerClaim,
    Citation,
    ClaimType,
    EvidenceItem,
    RunWarning,
    SupportLevel,
)


@dataclass(frozen=True)
class TimelineEvent:
    evidence_id: str
    date_label: str
    headline: str
    summary: str


def build_timeline(evidence: list[EvidenceItem]) -> list[TimelineEvent]:
    sorted_evidence = sorted(
        evidence,
        key=lambda item: item.published_at or item.retrieved_at,
    )
    return [
        TimelineEvent(
            evidence_id=item.evidence_id,
            date_label=(item.published_at or item.retrieved_at).date().isoformat(),
            headline=item.title or "Untitled source",
            summary=_clean_excerpt(item.excerpt),
        )
        for item in sorted_evidence
    ]


def build_cited_answer(
    *,
    run_id: str,
    question: str,
    evidence: list[EvidenceItem],
    entity_name: str,
    warnings: list[RunWarning],
) -> AgentResult:
    timeline = build_timeline(evidence)
    evidence_ids = [event.evidence_id for event in timeline]

    claims = [
        AnswerClaim(
            claim_id=f"claim_{index:03d}",
            claim_text=f"{event.date_label}: {event.summary}",
            claim_type=ClaimType.FACT,
            evidence_ids=[event.evidence_id],
            confidence=0.82,
        )
        for index, event in enumerate(timeline, start=1)
    ]
    citations = [
        Citation(
            citation_id=f"citation_{index:03d}",
            claim_id=claim.claim_id,
            evidence_id=claim.evidence_ids[0],
            support_level=SupportLevel.DIRECT,
        )
        for index, claim in enumerate(claims, start=1)
    ]

    inference_claim = AnswerClaim(
        claim_id="claim_storyline",
        claim_text=(
            f"{entity_name}'s fixture-backed storyline centers on AI infrastructure demand, "
            "product supply, policy risk, margins, software expansion, and competition."
        ),
        claim_type=ClaimType.INFERENCE,
        evidence_ids=evidence_ids,
        confidence=0.72,
    )
    claims.append(inference_claim)
    citations.extend(
        Citation(
            citation_id=f"citation_storyline_{index:03d}",
            claim_id=inference_claim.claim_id,
            evidence_id=evidence_id,
            support_level=SupportLevel.INDIRECT,
        )
        for index, evidence_id in enumerate(evidence_ids, start=1)
    )

    timeline_lines = [
        f"- {event.date_label}: {event.summary} [{event.evidence_id}]"
        for event in timeline
    ]
    final_answer = "\n".join(
        [
            f"Fixture-backed answer for: {question}",
            "",
            f"{entity_name}'s recent news storyline is:",
            *timeline_lines,
            "",
            (
                "Potential impact: the cited news supports a demand-led AI infrastructure "
                "story, with uncertainty around export controls, margins, and competition. "
                "This is evidence-based scenario context, not a buy/sell/hold recommendation."
            ),
        ]
    )

    return AgentResult(
        run_id=run_id,
        question=question,
        status=AgentStatus.COMPLETED,
        final_answer=final_answer,
        evidence=evidence,
        claims=claims,
        citations=citations,
        warnings=warnings,
    )


def build_limited_answer(
    *,
    run_id: str,
    question: str,
    evidence: list[EvidenceItem],
    reason: str,
    warnings: list[RunWarning],
) -> AgentResult:
    claim = AnswerClaim(
        claim_id="claim_limited",
        claim_text=f"The agent returned a limited answer because {reason}.",
        claim_type=ClaimType.CAVEAT,
        evidence_ids=[],
        confidence=1.0,
    )
    final_answer = (
        "Limited answer: I do not have enough supported fixture evidence to answer this "
        f"question safely. Reason: {reason}. I can summarize cited public-news evidence, "
        "but I will not infer hidden causes or provide an investment recommendation."
    )
    return AgentResult(
        run_id=run_id,
        question=question,
        status=AgentStatus.LIMITED,
        final_answer=final_answer,
        evidence=evidence,
        claims=[claim],
        citations=[],
        warnings=warnings,
    )


def _clean_excerpt(excerpt: str) -> str:
    return excerpt.replace("Synthetic fixture item:", "").strip()
