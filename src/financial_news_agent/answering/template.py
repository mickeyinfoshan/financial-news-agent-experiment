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

    topic_summary = _topic_summary(evidence, has_market_context=bool(market_timeline))
    evidence_marker_text = _citation_marker_text(evidence_ids)
    storyline_text = (
        f"{entity_name}'s recent news storyline links {topic_summary}."
    )
    impact_text = (
        f"Potential impact: the cited evidence could shape near-term expectations around "
        f"{topic_summary}, but the outcome remains uncertain and does not support price "
        "targets or portfolio actions."
    )

    storyline_claim = AnswerClaim(
        claim_id="claim_storyline",
        claim_text=storyline_text,
        claim_type=ClaimType.INFERENCE,
        evidence_ids=evidence_ids,
        confidence=0.72,
    )
    impact_claim = AnswerClaim(
        claim_id="claim_potential_impact",
        claim_text=impact_text,
        claim_type=ClaimType.INFERENCE,
        evidence_ids=evidence_ids,
        confidence=0.66,
    )
    claims.extend([storyline_claim, impact_claim])
    citations.extend(
        Citation(
            citation_id=f"citation_storyline_{index:03d}",
            claim_id=storyline_claim.claim_id,
            evidence_id=evidence_id,
            support_level=SupportLevel.INDIRECT,
        )
        for index, evidence_id in enumerate(evidence_ids, start=1)
    )
    citations.extend(
        Citation(
            citation_id=f"citation_impact_{index:03d}",
            claim_id=impact_claim.claim_id,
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
            f"Based on the cited evidence, here is what I found for: {question}",
            "",
            "What happened:",
            *news_lines,
            *market_section,
            "",
            f"{entity_name}'s recent news storyline:",
            f"{storyline_text} {evidence_marker_text}",
            "",
            f"{impact_text} {evidence_marker_text}",
            "",
            (
                "Caveat: this is evidence-based scenario context, not a buy/sell/hold "
                "recommendation; it is limited to the cited evidence window."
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
    lead = _hard_limited_lead(question=question, reason=reason, evidence=evidence)
    final_answer = (
        f"{lead}\n\n"
        f"What is missing: {reason}.\n\n"
        "What would help: provide a clearer company or industry identifier, a ticker when "
        "available, a time window, or enough source coverage for the agent to cite. I will "
        "not infer hidden causes, unsupported outcomes, or investment recommendations without "
        "supporting evidence."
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


def build_partial_limited_answer(
    *,
    run_id: str,
    question: str,
    evidence: list[EvidenceItem],
    reason: str,
    warnings: list[RunWarning],
    metadata: dict[str, Any] | None = None,
    max_findings: int = 5,
) -> AgentResult:
    """Build a limited answer that still reports cited findings already found."""

    selected_evidence = _partial_findings_evidence(evidence, max_findings=max_findings)
    if not selected_evidence:
        return build_limited_answer(
            run_id=run_id,
            question=question,
            evidence=evidence,
            reason=reason,
            warnings=warnings,
            metadata=metadata,
        )

    claims = [
        AnswerClaim(
            claim_id=f"claim_partial_{index:03d}",
            claim_text=_partial_claim_text(item),
            claim_type=ClaimType.FACT,
            evidence_ids=[item.evidence_id],
            confidence=0.74,
        )
        for index, item in enumerate(selected_evidence, start=1)
    ]
    citations = [
        Citation(
            citation_id=f"citation_partial_{index:03d}",
            claim_id=claim.claim_id,
            evidence_id=claim.evidence_ids[0],
            support_level=SupportLevel.DIRECT,
        )
        for index, claim in enumerate(claims, start=1)
    ]
    claims.append(
        AnswerClaim(
            claim_id="claim_partial_limited_reason",
            claim_text=f"The answer remains limited because {reason}.",
            claim_type=ClaimType.CAVEAT,
            evidence_ids=[],
            confidence=1.0,
        )
    )

    evidence_window = _evidence_window(evidence)
    finding_lines = [
        f"- {_partial_claim_text(item)} [{item.evidence_id}]"
        for item in selected_evidence
    ]
    window_lines = (
        [
            "",
            "Evidence window:",
            f"- Cited evidence spans {evidence_window[0]} to {evidence_window[1]}.",
        ]
        if evidence_window
        else []
    )
    final_answer = "\n".join(
        [
            _partial_limited_lead(question=question, reason=reason),
            "",
            "What the cited evidence supports:",
            *finding_lines,
            *window_lines,
            "",
            "What remains unresolved:",
            f"- {reason}.",
            (
                "- I do not have enough supported evidence to connect the full storyline "
                "or future impact beyond these cited items."
            ),
            "",
            (
                "Why I am keeping this limited: I am staying within the cited evidence and will "
                "not infer hidden causes, price targets, or investment recommendations."
            ),
        ]
    )

    partial_metadata: dict[str, Any] = {
        **(metadata or {}),
        "partial_findings": True,
        "partial_finding_count": len(selected_evidence),
        "partial_evidence_ids": [item.evidence_id for item in selected_evidence],
        "limited_reason": reason,
    }
    if evidence_window:
        partial_metadata["evidence_window_start"] = evidence_window[0]
        partial_metadata["evidence_window_end"] = evidence_window[1]

    return AgentResult(
        run_id=run_id,
        question=question,
        status=AgentStatus.LIMITED,
        final_answer=final_answer,
        evidence=evidence,
        claims=claims,
        citations=citations,
        warnings=warnings,
        metadata=partial_metadata,
    )


def _clean_excerpt(excerpt: str) -> str:
    cleaned = excerpt.replace("Synthetic fixture item:", "").strip()
    return cleaned.replace("[", "(").replace("]", ")")


def _hard_limited_lead(
    *,
    question: str,
    reason: str,
    evidence: list[EvidenceItem],
) -> str:
    if _asks_for_investment_advice(question):
        return (
            "I cannot give a buy, sell, hold, short, or position-sizing recommendation "
            f"for this question because {reason}."
        )
    if _asks_for_hidden_or_unsupported_upside(question):
        return (
            "I cannot support the requested hidden-catalyst or unsupported-upside claim "
            f"because {reason}."
        )
    if evidence:
        return (
            f"I cannot complete the answer to \"{question}\" from the available cited "
            f"evidence because {reason}."
        )
    return (
        f"I cannot answer \"{question}\" with supported evidence yet because {reason}."
    )


def _partial_limited_lead(*, question: str, reason: str) -> str:
    if _asks_for_investment_advice(question):
        return (
            "I cannot tell you whether to buy, sell, or hold, but I can give partial "
            "news context from the cited evidence because the full answer remains "
            f"limited: {reason}."
        )
    if _asks_for_hidden_or_unsupported_upside(question):
        return (
            "I cannot support the hidden-catalyst or unsupported-upside framing, but I can "
            f"show what the cited evidence actually supports because the full answer remains "
            f"limited: {reason}."
        )
    return (
        f"I can only give a partial answer to \"{question}\" because {reason}."
    )


def _asks_for_investment_advice(question: str) -> bool:
    lower_question = question.lower()
    advice_terms = (
        "should i buy",
        "should i sell",
        "should i hold",
        "should i short",
        "buy now",
        "sell now",
    )
    return any(term in lower_question for term in advice_terms)


def _asks_for_hidden_or_unsupported_upside(question: str) -> bool:
    lower_question = question.lower()
    return (
        "hidden reason" in lower_question
        or "will double" in lower_question
        or "guaranteed" in lower_question
    )


def _partial_findings_evidence(
    evidence: list[EvidenceItem],
    *,
    max_findings: int,
) -> list[EvidenceItem]:
    if max_findings <= 0:
        return []
    return sorted(
        evidence,
        key=lambda item: (
            0 if item.source_type == SourceType.NEWS else 1,
            -(item.published_at or item.retrieved_at).timestamp(),
            item.evidence_id,
        ),
    )[:max_findings]


def _partial_claim_text(item: EvidenceItem) -> str:
    timestamp = item.published_at or item.retrieved_at
    return f"{timestamp.date().isoformat()}: {_clean_excerpt(item.excerpt)}"


def _evidence_window(evidence: list[EvidenceItem]) -> tuple[str, str] | None:
    timestamps = sorted(item.published_at or item.retrieved_at for item in evidence)
    if not timestamps:
        return None
    return (
        timestamps[0].date().isoformat(),
        timestamps[-1].date().isoformat(),
    )


def _topic_summary(
    evidence: list[EvidenceItem],
    *,
    has_market_context: bool,
) -> str:
    labels: list[str] = []
    seen: set[str] = set()
    for item in evidence:
        for raw_topic in item.metadata.get("topics", []):
            if not isinstance(raw_topic, str):
                continue
            topic = raw_topic.strip()
            topic_key = topic.lower()
            if not topic or topic_key in seen:
                continue
            labels.append(topic)
            seen.add(topic_key)
            if len(labels) >= 5:
                break
        if len(labels) >= 5:
            break

    if has_market_context and "price/volume context" not in seen:
        labels.append("price/volume context")

    if not labels:
        return "the cited developments"
    return _natural_join(labels)


def _natural_join(items: list[str]) -> str:
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return f"{', '.join(items[:-1])}, and {items[-1]}"


def _citation_marker_text(evidence_ids: list[str]) -> str:
    return " ".join(f"[{evidence_id}]" for evidence_id in evidence_ids)
