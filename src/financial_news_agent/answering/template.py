"""Template answer generator used for offline fallback and regression tests."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from financial_news_agent.answering.base import AnswerGenerationContext
from financial_news_agent.models import (
    AgentResult,
    AgentStatus,
    AnswerClaim,
    Citation,
    ClaimType,
    EvidenceItem,
    RunWarning,
    SourceType,
    SupportLevel,
)

TEMPLATE_ONLY_PHRASES = ("Fixture-backed answer for:",)


@dataclass(frozen=True)
class TimelineEvent:
    evidence_id: str
    date_label: str
    headline: str
    summary: str


class TemplateAnswerGenerator:
    """Current deterministic answer generator, kept as the explicit template path."""

    def generate_answer(self, context: AnswerGenerationContext) -> AgentResult:
        return build_cited_answer(
            run_id=context.run_id,
            question=context.question,
            evidence=context.evidence,
            entity_name=context.entity_name,
            warnings=list(context.warnings),
        )


def contains_template_only_phrase(text: str) -> bool:
    return any(phrase in text for phrase in TEMPLATE_ONLY_PHRASES)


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
    metadata: dict[str, Any] | None = None,
) -> AgentResult:
    news_timeline = build_timeline(
        [item for item in evidence if item.source_type == SourceType.NEWS]
    )
    market_timeline = build_timeline(
        [item for item in evidence if item.source_type == SourceType.MARKET_DATA]
    )
    evidence_ids = [item.evidence_id for item in evidence]

    claims = [
        AnswerClaim(
            claim_id=f"claim_news_{index:03d}",
            claim_text=f"{event.date_label}: {event.summary}",
            claim_type=ClaimType.FACT,
            evidence_ids=[event.evidence_id],
            confidence=0.82,
        )
        for index, event in enumerate(news_timeline, start=1)
    ]
    claims.extend(
        AnswerClaim(
            claim_id=f"claim_market_{index:03d}",
            claim_text=f"{event.date_label}: {event.summary}",
            claim_type=ClaimType.FACT,
            evidence_ids=[event.evidence_id],
            confidence=0.78,
        )
        for index, event in enumerate(market_timeline, start=1)
    )
    citations = [
        Citation(
            citation_id=f"citation_{index:03d}",
            claim_id=claim.claim_id,
            evidence_id=claim.evidence_ids[0],
            support_level=SupportLevel.DIRECT,
        )
        for index, claim in enumerate(claims, start=1)
    ]

    storyline_focus = (
        "product supply, policy risk, margins, software expansion, competition, and "
        "the cited price/volume context"
        if market_timeline
        else "product supply, policy risk, margins, software expansion, and competition"
    )
    inference_claim = AnswerClaim(
        claim_id="claim_storyline",
        claim_text=(
            f"{entity_name}'s fixture-backed storyline centers on AI infrastructure demand, "
            f"{storyline_focus}."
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

    news_lines = [
        f"- {event.date_label}: {event.summary} [{event.evidence_id}]"
        for event in news_timeline
    ]
    market_lines = [
        f"- {event.date_label}: {event.summary} [{event.evidence_id}]"
        for event in market_timeline
    ]
    market_section = (
        ["", "Market context:", *market_lines]
        if market_lines
        else []
    )
    final_answer = "\n".join(
        [
            f"Fixture-backed answer for: {question}",
            "",
            f"{entity_name}'s recent news storyline is:",
            *news_lines,
            *market_section,
            "",
            (
                "Potential impact: the cited evidence supports a demand-led AI infrastructure "
                "story, with uncertainty around export controls, margins, competition, and "
                "whether any price/volume moves persist. "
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
        metadata=metadata or {},
    )


def build_limited_answer(
    *,
    run_id: str,
    question: str,
    evidence: list[EvidenceItem],
    reason: str,
    warnings: list[RunWarning],
    metadata: dict[str, Any] | None = None,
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
        metadata=metadata or {},
    )


def _clean_excerpt(excerpt: str) -> str:
    return excerpt.replace("Synthetic fixture item:", "").strip()
