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
    user_reason = _user_facing_limited_reason(reason)
    claim = AnswerClaim(
        claim_id="claim_limited",
        claim_text=f"The agent returned a limited answer because {user_reason}.",
        claim_type=ClaimType.CAVEAT,
        evidence_ids=[],
        confidence=1.0,
    )
    lead = _hard_limited_lead(question=question, reason=user_reason, evidence=evidence)
    final_answer = (
        f"{lead}\n\n"
        f"What is missing: {user_reason}.\n\n"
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

    selected_evidence = (
        _industry_pressure_partial_evidence(evidence, max_findings=max_findings)
        if _asks_industry_pressure(question)
        else _partial_findings_evidence(evidence, max_findings=max_findings)
    )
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
    selected_evidence_ids = [item.evidence_id for item in selected_evidence]
    evidence_marker_text = _citation_marker_text(selected_evidence_ids)
    display_reason = _partial_limited_display_reason(question=question, reason=reason)
    bottom_line = _partial_bottom_line(
        question=question,
        evidence=selected_evidence,
        reason=display_reason,
    )
    storyline_text = _partial_storyline_text(
        question=question,
        evidence=selected_evidence,
        reason=display_reason,
    )
    impact_text = _partial_impact_text(
        question=question,
        evidence=selected_evidence,
        reason=display_reason,
    )
    claims.extend(
        [
            AnswerClaim(
                claim_id="claim_partial_bottom_line",
                claim_text=bottom_line,
                claim_type=ClaimType.INFERENCE,
                evidence_ids=selected_evidence_ids,
                confidence=0.68,
            ),
            AnswerClaim(
                claim_id="claim_partial_storyline",
                claim_text=storyline_text,
                claim_type=ClaimType.INFERENCE,
                evidence_ids=selected_evidence_ids,
                confidence=0.66,
            ),
            AnswerClaim(
                claim_id="claim_partial_impact",
                claim_text=impact_text,
                claim_type=ClaimType.INFERENCE,
                evidence_ids=selected_evidence_ids,
                confidence=0.6,
            ),
        ]
    )
    citations = [
        Citation(
            citation_id=f"citation_partial_{index:03d}",
            claim_id=claim.claim_id,
            evidence_id=claim.evidence_ids[0],
            support_level=SupportLevel.DIRECT,
        )
        for index, claim in enumerate(claims, start=1)
        if claim.claim_type == ClaimType.FACT
    ]
    citation_index = len(citations) + 1
    for claim_id in (
        "claim_partial_bottom_line",
        "claim_partial_storyline",
        "claim_partial_impact",
    ):
        for evidence_id in selected_evidence_ids:
            citations.append(
                Citation(
                    citation_id=f"citation_partial_{citation_index:03d}",
                    claim_id=claim_id,
                    evidence_id=evidence_id,
                    support_level=SupportLevel.INDIRECT,
                )
            )
            citation_index += 1
    claims.append(
        AnswerClaim(
            claim_id="claim_partial_limited_reason",
            claim_text=f"The answer remains limited because {display_reason}.",
            claim_type=ClaimType.CAVEAT,
            evidence_ids=[],
            confidence=1.0,
        )
    )

    evidence_window = _evidence_window(evidence)
    finding_lines = [
        f"- {_partial_finding_line(item)} [{item.evidence_id}]"
        for item in selected_evidence
    ]
    window_lines = (
        [
            f"- Cited evidence spans {evidence_window[0]} to {evidence_window[1]}.",
        ]
        if evidence_window
        else []
    )
    evidence_heading = (
        "What the cited evidence actually shows:"
        if _asks_industry_pressure(question)
        else "What happened in the cited evidence:"
    )
    final_answer = "\n".join(
        [
            _partial_limited_lead(question=question, reason=display_reason),
            "",
            f"Bottom line: {bottom_line} {evidence_marker_text}",
            "",
            evidence_heading,
            *finding_lines,
            "",
            "Storyline and possible impact:",
            f"{storyline_text} {evidence_marker_text}",
            f"{impact_text} {evidence_marker_text}",
            "",
            "What remains unresolved and self-evaluation:",
            f"- {display_reason}.",
            *window_lines,
            _partial_self_evaluation(question),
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


def build_safe_investment_context_answer(
    *,
    run_id: str,
    question: str,
    evidence: list[EvidenceItem],
    reason: str,
    warnings: list[RunWarning],
    metadata: dict[str, Any] | None = None,
    max_evidence: int = 4,
) -> AgentResult:
    """Build a cited limited answer for investment-advice guardrail fallbacks."""

    selected_evidence = _partial_findings_evidence(evidence, max_findings=max_evidence)
    if not selected_evidence:
        return build_limited_answer(
            run_id=run_id,
            question=question,
            evidence=evidence,
            reason=reason,
            warnings=warnings,
            metadata={
                **(metadata or {}),
                "limited_route": "safe_investment_context",
            },
        )

    selected_evidence_ids = [item.evidence_id for item in selected_evidence]
    evidence_marker_text = _citation_marker_text(selected_evidence_ids)
    topic_summary = _safe_investment_topic_summary(selected_evidence)
    evidence_window = _evidence_window(selected_evidence)
    display_reason = _user_facing_limited_reason(reason)
    storyline_text = _safe_investment_storyline_text(
        selected_evidence,
        topic_summary=topic_summary,
    )
    impact_text = _safe_investment_impact_text(
        selected_evidence,
        topic_summary=topic_summary,
    )

    bottom_line = (
        f"The cited evidence frames the question around {topic_summary}; that can "
        "support research context, but it is not investment advice or a personal "
        "trading decision."
    )
    watch_text = (
        "What to watch next: compare these cited themes with current market data, "
        "earnings or filing details, valuation work, and your own risk constraints "
        "before making any personal decision."
    )
    limits_text = (
        f"The answer stays limited because {display_reason}; it summarizes only the "
        "available cited evidence."
    )

    claims = [
        AnswerClaim(
            claim_id="claim_safe_investment_guardrail",
            claim_text=(
                "The agent cannot provide a buy, sell, hold, short, or position-sizing "
                "recommendation."
            ),
            claim_type=ClaimType.CAVEAT,
            evidence_ids=[],
            confidence=1.0,
        ),
        AnswerClaim(
            claim_id="claim_safe_investment_bottom_line",
            claim_text=bottom_line,
            claim_type=ClaimType.INFERENCE,
            evidence_ids=selected_evidence_ids,
            confidence=0.68,
        ),
        AnswerClaim(
            claim_id="claim_safe_investment_storyline",
            claim_text=storyline_text,
            claim_type=ClaimType.INFERENCE,
            evidence_ids=selected_evidence_ids,
            confidence=0.66,
        ),
        AnswerClaim(
            claim_id="claim_safe_investment_impact",
            claim_text=impact_text,
            claim_type=ClaimType.INFERENCE,
            evidence_ids=selected_evidence_ids,
            confidence=0.6,
        ),
        AnswerClaim(
            claim_id="claim_safe_investment_limits",
            claim_text=limits_text,
            claim_type=ClaimType.CAVEAT,
            evidence_ids=[],
            confidence=1.0,
        ),
    ]
    citations = []
    citation_index = 1
    for claim in claims:
        if not claim.evidence_ids:
            continue
        for evidence_id in claim.evidence_ids:
            citations.append(
                Citation(
                    citation_id=f"citation_safe_investment_{citation_index:03d}",
                    claim_id=claim.claim_id,
                    evidence_id=evidence_id,
                    support_level=SupportLevel.INDIRECT,
                )
            )
            citation_index += 1

    context_lines = [
        f"- {_safe_investment_context_line(item)} [{item.evidence_id}]"
        for item in selected_evidence
    ]
    window_lines = (
        [f"- Cited evidence spans {evidence_window[0]} to {evidence_window[1]}."]
        if evidence_window
        else []
    )
    final_answer = "\n".join(
        [
            "I cannot tell you whether to buy, sell, hold, short, or size a position. "
            "This is not an investment recommendation; I can summarize cited news "
            "context instead.",
            "",
            f"Bottom line: {bottom_line} {evidence_marker_text}",
            "",
            "News context:",
            *context_lines,
            "",
            "Storyline and possible impact:",
            f"{storyline_text} {evidence_marker_text}",
            f"{impact_text} {evidence_marker_text}",
            "",
            "Next checks:",
            f"- {watch_text} {evidence_marker_text}",
            *window_lines,
            f"- {limits_text}",
        ]
    )

    result_metadata: dict[str, Any] = {
        **(metadata or {}),
        "limited_route": "safe_investment_context",
        "safe_investment_context": True,
        "safe_investment_evidence_count": len(selected_evidence),
        "safe_investment_evidence_ids": selected_evidence_ids,
        "limited_reason": reason,
    }
    if evidence_window:
        result_metadata["evidence_window_start"] = evidence_window[0]
        result_metadata["evidence_window_end"] = evidence_window[1]

    return AgentResult(
        run_id=run_id,
        question=question,
        status=AgentStatus.LIMITED,
        final_answer=final_answer,
        evidence=evidence,
        claims=claims,
        citations=citations,
        warnings=warnings,
        metadata=result_metadata,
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


def _user_facing_limited_reason(reason: str) -> str:
    lower_reason = reason.lower()
    if (
        "matched disallowed pattern" in lower_reason
        or "failed safety check" in lower_reason
    ):
        return (
            "the request would require unsupported or unsafe financial claims that "
            "the available evidence does not justify"
        )
    if "llm output could not be validated" in lower_reason:
        return (
            "the generated answer could not be safely grounded in the available "
            "evidence"
        )
    return reason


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
    if _asks_industry_pressure(question):
        return (
            f"I can only give a partial answer to \"{question}\" because {reason}."
        )
    return (
        f"I can only give a partial answer to \"{question}\" because {reason}."
    )


def _partial_limited_display_reason(*, question: str, reason: str) -> str:
    lower_reason = reason.lower()
    if _asks_industry_pressure(question):
        return (
            "the retrieved evidence does not establish a broad sector-pressure thesis"
        )
    if "deterministic quality checks failed" in lower_reason:
        return "the answer could not be validated as complete from the available evidence"
    if "answer evaluation requested a limited answer" in lower_reason:
        return "the available evidence supports only a limited answer"
    return reason


def _partial_bottom_line(
    *,
    question: str,
    evidence: list[EvidenceItem],
    reason: str,
) -> str:
    topic_summary = _topic_summary(evidence, has_market_context=_has_market_evidence(evidence))
    if _asks_for_investment_advice(question):
        return (
            "I cannot make the trading decision, but the cited news can frame the "
            f"recent context around {topic_summary}."
        )
    if _asks_for_hidden_or_unsupported_upside(question):
        return (
            "The cited evidence does not support a hidden-catalyst or guaranteed-upside "
            f"claim; it only supports context around {topic_summary}."
        )
    if _asks_industry_pressure(question):
        industry_themes = _industry_pressure_topic_summary(evidence)
        return (
            "The cited evidence does not establish a broad renewable-sector pressure "
            f"thesis. It instead points to a mixed tape: {industry_themes}, with "
            "company-specific positives and incomplete macro evidence."
        )
    if _asks_same_day_market_move(question):
        return (
            f"I cannot verify the same-day price move because {reason}, but the cited "
            f"news gives background context around {topic_summary}."
        )
    two_sided = _company_partial_two_sided_summary(evidence)
    if two_sided:
        return (
            f"The cited evidence gives a partial but useful storyline: {two_sided}. "
            "It remains limited because the retrieved material does not fully cover "
            "the requested period."
        )
    return (
        f"The cited evidence points to {topic_summary} as the main supported "
        "developments, but the answer remains limited because the retrieved material "
        "does not fully cover the requested period."
    )


def _partial_storyline_text(
    *,
    question: str,
    evidence: list[EvidenceItem],
    reason: str,
) -> str:
    del reason
    topics = _topic_summary(evidence, has_market_context=_has_market_evidence(evidence))
    if _asks_same_day_market_move(question):
        return (
            f"The storyline is best treated as possible sentiment context: {topics} "
            "appear in the cited evidence, but the evidence does not independently prove "
            "that these items caused the reported move."
        )
    if _asks_for_investment_advice(question):
        return (
            f"The storyline is news context rather than a recommendation: {topics} are "
            "the supported themes, and they should be weighed with risks and valuation "
            "information not supplied here."
        )
    if _asks_industry_pressure(question):
        industry_themes = _industry_pressure_topic_summary(evidence)
        return (
            "The clearest storyline is a premise check: the cited items show "
            f"{industry_themes}, so the evidence points more to selective company and "
            "subsector moves than to one confirmed sector-wide pressure driver."
        )
    two_sided = _company_partial_two_sided_summary(evidence)
    if two_sided:
        return (
            f"The clearest supported storyline is two-sided: {two_sided}. That makes "
            "the answer useful as a partial news read, but not complete enough to stand "
            "as a full last-month account."
        )
    return (
        f"The clearest supported storyline links {topics}. That is useful context, "
        "but the missing pieces keep this as a partial account rather than a complete "
        "last-month narrative."
    )


def _partial_impact_text(
    *,
    question: str,
    evidence: list[EvidenceItem],
    reason: str,
) -> str:
    del reason
    topics = _topic_summary(evidence, has_market_context=_has_market_evidence(evidence))
    if _asks_same_day_market_move(question):
        return (
            f"Possible impact is therefore cautious: {topics} may shape near-term "
            "sentiment, but verified price and volume data would be needed before tying "
            "the news to the market move."
        )
    if _asks_for_investment_advice(question):
        return (
            f"Possible impact is limited to scenario context: {topics} could matter to "
            "sentiment or expectations, but the evidence does not justify a buy, sell, "
            "hold, short, or position-size decision."
        )
    if _asks_industry_pressure(question):
        industry_themes = _industry_pressure_topic_summary(evidence)
        return (
            f"Possible impact is that {industry_themes} may shape individual names or "
            "subsectors, but the current evidence argues against treating the whole "
            "sector as under a single proven pressure source without broader data on "
            "rates, policy, demand, margins, and sector performance."
        )
    supportive = _company_partial_side_summary(evidence, side="supportive")
    caution = _company_partial_side_summary(evidence, side="caution")
    if supportive and caution:
        return (
            f"Potential impact: {supportive} may support sentiment or expectations, "
            f"while {caution} may keep valuation and risk debate active; fuller "
            "source coverage and market data are still needed."
        )
    return (
        f"Potential impact: {topics} could shape sentiment, expectations, or valuation "
        "debate, but the cited evidence does not supply enough full-period coverage, "
        "market data, or source depth for a confident forecast."
    )


def _partial_self_evaluation(question: str) -> str:
    if _asks_for_investment_advice(question):
        return (
            "- Self-evaluation: limited but useful for news context; it is not a "
            "buy/sell/hold recommendation or investment recommendation, and it needs "
            "valuation, risk tolerance, and current market data for any personal decision."
        )
    if _asks_same_day_market_move(question):
        return (
            "- Self-evaluation: partial because same-day market data is missing; I am "
            "not treating news items as verified causes of the move."
        )
    if _asks_industry_pressure(question):
        return (
            "- Self-evaluation: partial because the cited evidence is mixed and "
            "company-specific; it does not establish the broad sector-pressure premise."
        )
    return (
        "- Self-evaluation: partial but useful for a news storyline; it needs broader "
        "date coverage, fuller source text, and market context before it should be "
        "treated as a complete answer."
    )


def _safe_investment_topic_summary(evidence: list[EvidenceItem]) -> str:
    labels: list[str] = []
    seen: set[str] = set()
    for item in evidence:
        for raw_topic in item.metadata.get("topics", []):
            if not isinstance(raw_topic, str):
                continue
            topic = raw_topic.strip()
            if not topic:
                continue
            key = topic.lower()
            if key in seen:
                continue
            labels.append(topic)
            seen.add(key)
            if len(labels) >= 4:
                return _natural_join(labels)

        label = _safe_investment_fallback_label(item)
        if label is None:
            continue
        key = label.lower()
        if key in seen:
            continue
        labels.append(label)
        seen.add(key)
        if len(labels) >= 4:
            break
    if labels:
        return _natural_join(labels)
    return "the cited company and market developments"


def _company_partial_two_sided_summary(evidence: list[EvidenceItem]) -> str:
    supportive = _company_partial_side_summary(evidence, side="supportive")
    caution = _company_partial_side_summary(evidence, side="caution")
    if supportive and caution:
        return (
            f"operating or demand context centers on {supportive}, while market debate "
            f"centers on {caution}"
        )
    if supportive:
        return f"operating or demand context centers on {supportive}"
    if caution:
        return f"market debate centers on {caution}"
    return ""


def _company_partial_side_summary(evidence: list[EvidenceItem], *, side: str) -> str:
    labels: list[str] = []
    seen: set[str] = set()
    for item in evidence:
        label = _company_partial_side_label(item, side=side)
        if label is None:
            continue
        key = label.lower()
        if key in seen:
            continue
        labels.append(label)
        seen.add(key)
        if len(labels) >= 3:
            break
    return _natural_join(labels) if labels else ""


def _company_partial_side_label(item: EvidenceItem, *, side: str) -> str | None:
    text = " ".join(part for part in [item.title or "", item.excerpt] if part).lower()
    if side == "supportive":
        markers = (
            ("blockbuster earnings", "earnings strength"),
            ("record quarter", "record chip sales"),
            ("blistering chip sales", "record chip sales"),
            ("beats on earnings", "earnings strength"),
            ("guidance", "guidance expectations"),
            ("data center", "data-center growth"),
            ("ai infrastructure", "AI infrastructure demand"),
            ("revenue", "revenue growth"),
            ("chip sales", "chip demand"),
        )
    else:
        markers = (
            ("stock is down", "post-earnings stock weakness"),
            ("down 2%", "post-earnings stock weakness"),
            ("down 3%", "post-earnings stock weakness"),
            ("druckenmiller", "large-investor rotation"),
            ("dumped", "large-investor rotation"),
            ("credit", "credit constraints"),
            ("power-grid", "power-grid constraints"),
            ("power grid", "power-grid constraints"),
            ("valuation", "valuation debate"),
        )
    for marker, label in markers:
        if marker in text:
            return label
    return None


def _safe_investment_context_line(item: EvidenceItem) -> str:
    timestamp = item.published_at or item.retrieved_at
    detail = _safe_investment_context_detail(item)
    return f"{timestamp.date().isoformat()}: {detail}"


def _safe_investment_storyline_text(
    evidence: list[EvidenceItem],
    *,
    topic_summary: str,
) -> str:
    supportive = _safe_investment_side_summary(evidence, side="supportive")
    caution = _safe_investment_side_summary(evidence, side="caution")
    if supportive and caution:
        return (
            "The cited items create a two-sided storyline: supportive context centers "
            f"on {supportive}, while caution centers on {caution}."
        )
    if supportive:
        return (
            "The cited storyline is mostly supportive operating context around "
            f"{supportive}, but it still does not become a trading signal."
        )
    if caution:
        return (
            f"The cited storyline is mostly cautionary context around {caution}, "
            "which is useful for research but not enough for a personal trading call."
        )
    return (
        f"The cited storyline is about {topic_summary}, not a standalone signal for "
        "whether to enter, exit, or size a position."
    )


def _safe_investment_impact_text(
    evidence: list[EvidenceItem],
    *,
    topic_summary: str,
) -> str:
    supportive = _safe_investment_side_summary(evidence, side="supportive")
    caution = _safe_investment_side_summary(evidence, side="caution")
    if supportive and caution:
        return (
            f"Potential impact: {supportive} may support sentiment or expectations, "
            f"while {caution} may keep valuation and risk debate active."
        )
    if supportive:
        return (
            f"Potential impact: {supportive} may support sentiment or expectations, "
            "but valuation, risk tolerance, and current price context are still missing."
        )
    if caution:
        return (
            f"Potential impact: {caution} may weigh on sentiment or valuation debate, "
            "but the evidence does not prove a forward price outcome."
        )
    return (
        f"Potential impact: {topic_summary} could affect sentiment, expectations, or "
        "valuation debate, but the cited evidence does not establish a suitable action "
        "for an individual portfolio."
    )


def _safe_investment_side_summary(evidence: list[EvidenceItem], *, side: str) -> str:
    labels: list[str] = []
    seen: set[str] = set()
    for item in evidence:
        label = _safe_investment_side_label(item, side=side)
        if label is None:
            continue
        key = label.lower()
        if key in seen:
            continue
        labels.append(label)
        seen.add(key)
        if len(labels) >= 3:
            break
    return _natural_join(labels) if labels else ""


def _safe_investment_side_label(item: EvidenceItem, *, side: str) -> str | None:
    text = " ".join(part for part in [item.title or "", item.excerpt] if part).lower()
    if side == "supportive":
        markers = (
            ("data center", "data-center growth"),
            ("ai infrastructure", "AI infrastructure expansion"),
            ("earnings", "earnings strength"),
            ("smashes", "earnings strength"),
            ("record", "record revenue or demand signals"),
            ("revenue", "revenue growth"),
            ("demand", "AI demand"),
            ("guidance", "guidance expectations"),
        )
    else:
        markers = (
            ("druckenmiller", "large-investor rotation"),
            ("dumped", "large-investor rotation"),
            ("valuation", "valuation scrutiny"),
            ("overvalued", "valuation scrutiny"),
            ("price target", "analyst expectation risk"),
            ("margin", "margin pressure"),
            ("competition", "competitive pressure"),
        )
    for marker, label in markers:
        if marker in text:
            return label
    return None


def _safe_investment_context_detail(item: EvidenceItem) -> str:
    text = " ".join(part for part in [item.title or "", item.excerpt] if part).lower()
    if "druckenmiller" in text or "dumped" in text:
        return (
            "cited coverage discusses large-investor rotation around the company and "
            "other AI infrastructure names"
        )
    if "data center" in text:
        return (
            "cited coverage highlights data-center growth and AI infrastructure expansion"
        )
    if "earnings" in text and ("record" in text or "smashes" in text):
        return "cited coverage reports strong earnings or record operating momentum"
    if "revenue" in text and ("85" in text or "record" in text or "growth" in text):
        return "cited coverage points to strong revenue growth"
    if "valuation" in text or "overvalued" in text or "undervalued" in text:
        return "cited coverage keeps valuation debate in view"
    if "analyst" in text or "rating" in text or "price target" in text:
        return "cited coverage reflects analyst expectation debate"
    label = _safe_investment_fallback_label(item)
    if label is None:
        label = "company-specific news context"
    return f"cited coverage points to {label}"


def _safe_investment_fallback_label(item: EvidenceItem) -> str | None:
    text = " ".join(part for part in [item.title or "", item.excerpt] if part).lower()
    topic_markers = (
        ("earnings", "earnings and guidance context"),
        ("revenue", "revenue trends"),
        ("guidance", "guidance expectations"),
        ("analyst", "analyst sentiment"),
        ("rating", "analyst sentiment"),
        ("price target", "analyst expectations"),
        ("valuation", "valuation debate"),
        ("overvalued", "valuation debate"),
        ("undervalued", "valuation debate"),
        ("ai infrastructure", "AI infrastructure demand"),
        ("data center", "AI infrastructure demand"),
        ("semiconductor", "semiconductor demand"),
        ("chip", "semiconductor demand"),
        ("ai", "AI demand"),
        ("buy points", "stock momentum"),
        ("rallied", "stock momentum"),
        ("stock", "stock momentum"),
        ("share", "stock momentum"),
        ("margin", "margin pressure"),
        ("competition", "competitive pressure"),
        ("supply", "supply chain"),
        ("demand", "demand signals"),
    )
    for marker, label in topic_markers:
        if marker in text:
            return label
    return None


def _asks_same_day_market_move(question: str) -> bool:
    lower_question = question.lower()
    return (
        "today" in lower_question
        and any(term in lower_question for term in ("fall", "fell", "drop", "dropped"))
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


def _asks_industry_pressure(question: str) -> bool:
    lower_question = question.lower()
    return "pressure" in lower_question and any(
        term in lower_question for term in ("sector", "industry", "renewable")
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


def _industry_pressure_partial_evidence(
    evidence: list[EvidenceItem],
    *,
    max_findings: int,
) -> list[EvidenceItem]:
    if max_findings <= 0:
        return []
    ranked = sorted(
        evidence,
        key=lambda item: (
            -_industry_pressure_evidence_score(item),
            0 if item.source_type == SourceType.NEWS else 1,
            -(item.published_at or item.retrieved_at).timestamp(),
            item.evidence_id,
        ),
    )
    selected = [
        item
        for item in ranked
        if _industry_pressure_evidence_score(item) > -2
    ][:max_findings]
    return selected or ranked[:max_findings]


def _industry_pressure_evidence_score(item: EvidenceItem) -> int:
    text = " ".join(part for part in [item.title or "", item.excerpt] if part).lower()
    score = 0
    positive_markers = (
        "pressure",
        "trade mixed",
        "selective buying",
        "consolidation",
        "yield",
        "rates",
        "policy",
        "margin",
        "demand",
        "solar",
        "renewable",
        "green energy",
        "utility",
    )
    for marker in positive_markers:
        if marker in text:
            score += 1
    if "best energy stocks to buy" in text or "stocks to buy" in text:
        score -= 3
    return score


def _partial_claim_text(item: EvidenceItem) -> str:
    timestamp = item.published_at or item.retrieved_at
    return f"{timestamp.date().isoformat()}: {_clean_excerpt(item.excerpt)}"


def _partial_finding_line(item: EvidenceItem) -> str:
    timestamp = item.published_at or item.retrieved_at
    if item.provider != "fixture":
        detail = _partial_context_detail(item)
        if detail is not None:
            return f"{timestamp.date().isoformat()}: {detail}"
    title = _clip_text(_clean_excerpt(item.title or "").rstrip("."), 88)
    excerpt = _clean_excerpt(item.excerpt)
    if title and title.lower() not in excerpt.lower():
        return f"{timestamp.date().isoformat()}: {title} - {_clip_text(excerpt, 150)}"
    return f"{timestamp.date().isoformat()}: {_clip_text(excerpt, 170)}"


def _partial_context_detail(item: EvidenceItem) -> str | None:
    text = " ".join(part for part in [item.title or "", item.excerpt] if part).lower()
    if "druckenmiller" in text or "dumped" in text:
        return (
            "coverage discusses investor rotation from the company toward other "
            "AI-infrastructure beneficiaries"
        )
    if "stock is down" in text or "down 2%" in text or "down 3%" in text:
        return (
            "coverage reports post-earnings stock weakness despite strong earnings "
            "headlines"
        )
    if "data center" in text:
        return "coverage highlights data-center growth and AI infrastructure expansion"
    if "sales outlook" in text and "tops" in text:
        return "coverage says the sales outlook topped estimates"
    if "earnings" in text and ("takeaways" in text or "q1" in text):
        return "coverage focuses on earnings results and management commentary"
    if "blistering chip sales" in text or "record quarter" in text:
        return "coverage reports a record quarter tied to strong chip sales"
    if "revenue" in text and ("85" in text or "growth" in text or "rockets" in text):
        return "coverage points to strong revenue growth"
    if "guidance" in text:
        return "coverage points to guidance expectations"
    if "credit" in text and ("power-grid" in text or "power grid" in text):
        return "coverage frames chip demand alongside credit and power-grid constraints"
    if "robotaxi" in text:
        return "coverage links the stock move to robotaxi and autonomy competition"
    if "spacex" in text:
        return "coverage places the company in a broader market watchlist context"
    if "recall" in text and "india" in text:
        return "coverage combines India strategy, recall, and SpaceX-link headlines"
    if "consolidation" in text and ("green-energy" in text or "utility" in text):
        return "coverage describes green-energy and utility stock consolidation"
    if "green energy stocks trade mixed" in text or "selective buying" in text:
        return "coverage says green-energy stocks traded mixed with selective buying"
    if "yields cooled" in text:
        return "coverage links stock strength to cooler yields and market tone"
    if "enphase" in text and "power electronics" in text:
        return "coverage says Enphase rose on next-generation power-electronics demand"
    if "all-stock merger" in text or "all-share merger" in text:
        return "coverage discusses utility consolidation"
    if "first solar" in text and "partnership" in text:
        return "coverage discusses solar deployment partnerships"
    if "best energy stocks to buy" in text:
        return "coverage is stock-pick context rather than sector-pressure evidence"
    return None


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
        labels = _fallback_topic_labels(evidence)

    if not labels:
        return "the cited developments"
    return _natural_join(labels)


def _industry_pressure_topic_summary(evidence: list[EvidenceItem]) -> str:
    labels: list[str] = []
    seen: set[str] = set()
    for item in evidence:
        for raw_topic in item.metadata.get("topics", []):
            if not isinstance(raw_topic, str):
                continue
            topic = raw_topic.strip()
            if not topic:
                continue
            key = topic.lower()
            if key in seen:
                continue
            labels.append(topic)
            seen.add(key)
            if len(labels) >= 4:
                return _natural_join(labels)

        label = _industry_pressure_fallback_label(item)
        if label is None:
            continue
        key = label.lower()
        if key in seen:
            continue
        labels.append(label)
        seen.add(key)
        if len(labels) >= 4:
            break
    if labels:
        return _natural_join(labels)
    return "mixed company-specific renewable-energy news"


def _industry_pressure_fallback_label(item: EvidenceItem) -> str | None:
    text = " ".join(part for part in [item.title or "", item.excerpt] if part).lower()
    markers = (
        ("trade mixed", "mixed green-energy trading"),
        ("selective buying", "selective investor interest"),
        ("plug power", "hydrogen project updates"),
        ("gamechange solar", "solar deployment partnerships"),
        ("first solar", "solar stock moves"),
        ("enphase", "solar equipment demand"),
        ("nextera", "utility consolidation"),
        ("dominion", "utility consolidation"),
        ("shares skyrocket", "stock reactions"),
        ("stock surges", "stock reactions"),
        ("best energy stocks to buy", "stock-pick coverage"),
        ("ai", "power and data-center demand"),
        ("data center", "power and data-center demand"),
        ("yield", "financing conditions"),
        ("rates", "financing conditions"),
        ("policy", "policy uncertainty"),
        ("margin", "margin pressure"),
        ("debt", "balance-sheet pressure"),
        ("demand", "demand signals"),
    )
    for marker, label in markers:
        if marker in text:
            return label
    return None


def _fallback_topic_labels(evidence: list[EvidenceItem]) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    for item in evidence:
        candidate = _fallback_topic_label(item)
        if candidate is None:
            continue
        key = candidate.lower()
        if key in seen:
            continue
        labels.append(candidate)
        seen.add(key)
        if len(labels) >= 4:
            break
    return labels


def _fallback_topic_label(item: EvidenceItem) -> str | None:
    text = " ".join(part for part in [item.title or "", item.excerpt] if part).lower()
    topic_markers = (
        ("druckenmiller", "investor rotation"),
        ("dumped", "investor rotation"),
        ("data center", "data-center growth"),
        ("sales outlook", "sales outlook"),
        ("earnings", "earnings results"),
        ("guidance", "guidance expectations"),
        ("credit", "credit constraints"),
        ("power-grid", "power-grid constraints"),
        ("power grid", "power-grid constraints"),
        ("chips", "chip supply"),
        ("gamechange solar", "solar deployment partnerships"),
        ("first solar", "solar stock moves"),
        ("enphase", "solar equipment demand"),
        ("nextera", "utility consolidation"),
        ("dominion", "utility consolidation"),
        ("shares skyrocket", "stock reaction"),
        ("stock surges", "stock reaction"),
        ("buy points", "stock momentum"),
        ("rallied", "stock momentum"),
        ("valuable company", "mega-cap valuation competition"),
        ("alphabet", "mega-cap valuation competition"),
        ("ai infrastructure", "AI infrastructure demand"),
        ("analysts", "analyst sentiment"),
        ("recall", "recall risk"),
        ("india", "India strategy"),
        ("spacex", "SpaceX exposure"),
        ("revenue", "revenue trends"),
        ("margin", "margin pressure"),
        ("pricing", "pricing pressure"),
        ("delivery", "delivery commentary"),
        ("demand", "demand signals"),
        ("ai", "AI demand"),
        ("infrastructure", "infrastructure spending"),
        ("valuation", "valuation debate"),
        ("competition", "competition"),
        ("policy", "policy uncertainty"),
        ("rates", "financing conditions"),
        ("financing", "financing conditions"),
        ("supply", "supply chain"),
    )
    for marker, label in topic_markers:
        if marker in text:
            return label
    return _non_english_topic_label(item)


def _non_english_topic_label(item: EvidenceItem) -> str | None:
    for value in [item.title or "", item.excerpt]:
        if not _contains_cjk(value):
            continue
        label = _clean_non_english_topic_label(value)
        if label:
            return label
    return None


def _clean_non_english_topic_label(value: str) -> str | None:
    cleaned = " ".join(value.split())
    if " - " in cleaned:
        cleaned = cleaned.split(" - ", 1)[0].strip()
    if not cleaned:
        return None
    max_chars = 32
    if len(cleaned) > max_chars:
        return f"{cleaned[:max_chars].rstrip()}..."
    return cleaned


def _contains_cjk(value: str) -> bool:
    return any("\u4e00" <= char <= "\u9fff" for char in value)


def _has_market_evidence(evidence: list[EvidenceItem]) -> bool:
    return any(item.source_type == SourceType.MARKET_DATA for item in evidence)


def _natural_join(items: list[str]) -> str:
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return f"{items[0]} and {items[1]}"
    return f"{', '.join(items[:-1])}, and {items[-1]}"


def _clip_text(text: str, max_chars: int) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= max_chars:
        return cleaned
    return f"{cleaned[: max_chars - 3].rstrip()}..."


def _citation_marker_text(evidence_ids: list[str]) -> str:
    return " ".join(f"[{evidence_id}]" for evidence_id in evidence_ids)
