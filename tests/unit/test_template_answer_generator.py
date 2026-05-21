from datetime import UTC, datetime

from financial_news_agent.answering import (
    AnswerGenerationContext,
    TemplateAnswerGenerator,
    build_limited_answer,
    contains_template_only_phrase,
)
from financial_news_agent.models import AgentStatus, ClaimType, EvidenceItem, SourceItem, SourceType


def test_template_answer_generator_preserves_expected_answer_shape() -> None:
    news_evidence = _evidence(
        source_id="news-1",
        source_type=SourceType.NEWS,
        title="Nvidia supply update",
        published_at=datetime(2026, 5, 18, tzinfo=UTC),
        excerpt="Synthetic fixture item: Nvidia said supply improved.",
        evidence_id="ev_001_news-1",
    )
    market_evidence = _evidence(
        source_id="market-1",
        source_type=SourceType.MARKET_DATA,
        title="NVDA price and volume context",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        excerpt="Synthetic fixture market data: NVDA moved +2.0%.",
        evidence_id="ev_002_market-1",
    )

    result = TemplateAnswerGenerator().generate_answer(
        AnswerGenerationContext(
            run_id="run-1",
            question="What happened to Nvidia?",
            evidence=[news_evidence, market_evidence],
            entity_name="Nvidia",
            tickers=["NVDA"],
            minimum_evidence_count=1,
            warnings=[],
        )
    )

    assert result.status == AgentStatus.COMPLETED
    assert result.final_answer == "\n".join(
        [
            "Fixture-backed answer for: What happened to Nvidia?",
            "",
            "Nvidia's recent news storyline is:",
            "- 2026-05-18: Nvidia said supply improved. [ev_001_news-1]",
            "",
            "Market context:",
            "- 2026-05-20: Synthetic fixture market data: NVDA moved +2.0%. "
            "[ev_002_market-1]",
            "",
            (
                "Potential impact: the cited evidence supports a demand-led AI infrastructure "
                "story, with uncertainty around export controls, margins, competition, and "
                "whether any price/volume moves persist. "
                "This is evidence-based scenario context, not a buy/sell/hold recommendation."
            ),
        ]
    )
    assert [claim.claim_id for claim in result.claims] == [
        "claim_news_001",
        "claim_market_001",
        "claim_storyline",
    ]
    assert [citation.citation_id for citation in result.citations] == [
        "citation_001",
        "citation_002",
        "citation_storyline_001",
        "citation_storyline_002",
    ]


def test_template_only_phrase_detection() -> None:
    assert contains_template_only_phrase("Fixture-backed answer for: example") is True
    assert contains_template_only_phrase("A generated answer with citations [ev_001].") is False


def test_limited_answer_builder_remains_shared_fallback() -> None:
    result = build_limited_answer(
        run_id="run-1",
        question="Should I buy Nvidia?",
        evidence=[],
        reason="investment advice is out of scope",
        warnings=[],
    )

    assert result.status == AgentStatus.LIMITED
    assert result.claims[0].claim_type == ClaimType.CAVEAT
    assert "Limited answer" in result.final_answer


def _evidence(
    *,
    source_id: str,
    source_type: SourceType,
    title: str,
    published_at: datetime,
    excerpt: str,
    evidence_id: str,
) -> EvidenceItem:
    source = SourceItem(
        source_id=source_id,
        source_type=source_type,
        provider="fixture",
        title=title,
        published_at=published_at,
        retrieved_at=datetime(2026, 5, 21, tzinfo=UTC),
        excerpt=excerpt,
        raw_payload={"id": source_id},
    )
    return EvidenceItem.from_source(source, run_id="run-1", evidence_id=evidence_id)
