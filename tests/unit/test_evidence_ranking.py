from datetime import UTC, datetime

from financial_news_agent.answering.prompts import (
    PromptBuildContext,
    capped_excerpt,
    rank_evidence,
)
from financial_news_agent.models import EvidenceItem, SourceItem

AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def test_evidence_ranking_uses_formula_and_tiebreakers() -> None:
    top = _evidence(
        evidence_id="ev_001_top",
        source_id="top",
        provider="provider-a",
        title="Nvidia raises AI supply outlook",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        excerpt="Nvidia raised supply expectations for NVDA accelerators.",
        symbols=["NVDA"],
    )
    older_equal = _evidence(
        evidence_id="ev_002_older",
        source_id="older",
        provider="provider-b",
        title="Nvidia raises AI supply outlook",
        published_at=datetime(2026, 5, 19, tzinfo=UTC),
        excerpt="Nvidia raised supply expectations for NVDA accelerators.",
        symbols=["NVDA"],
    )
    unrelated = _evidence(
        evidence_id="ev_003_other",
        source_id="other",
        provider="provider-c",
        title="Unrelated sector note",
        published_at=datetime(2026, 5, 21, tzinfo=UTC),
        excerpt="A broad market update discussed indexes.",
        symbols=[],
    )

    ranked = rank_evidence(_context([older_equal, unrelated, top]))

    assert [item.evidence.evidence_id for item in ranked] == [
        "ev_001_top",
        "ev_002_older",
        "ev_003_other",
    ]
    assert ranked[0].score == 128.0
    assert ranked[0].ticker_match is True
    assert ranked[0].entity_match is True
    assert ranked[0].title_match is True
    assert ranked[0].recency_score == 18.0
    assert ranked[0].source_type_score == 5
    assert ranked[0].provider_diversity_score == 10.0


def test_capped_excerpt_prefers_paragraph_containing_entity() -> None:
    evidence = _evidence(
        evidence_id="ev_001",
        source_id="source",
        provider="provider",
        title="Supply note",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        excerpt=(
            "An unrelated opening paragraph discusses markets.\n\n"
            "Nvidia described a detailed supply update for accelerator availability. "
            "The paragraph contains enough detail to be selected before clipping."
        ),
        symbols=["NVDA"],
    )

    excerpt = capped_excerpt(
        evidence,
        tickers=["NVDA"],
        entity_name="Nvidia",
        max_excerpt_chars=90,
    )

    assert excerpt.startswith("Nvidia described")
    assert excerpt.endswith("...")
    assert len(excerpt) <= 93


def _context(evidence: list[EvidenceItem]) -> PromptBuildContext:
    return PromptBuildContext(
        question="What happened to Nvidia?",
        entity_name="Nvidia",
        tickers=["NVDA"],
        minimum_evidence_count=1,
        evidence=evidence,
        plan_metadata={
            "search_start_datetime": "2026-05-11T00:00:00+00:00",
            "search_end_datetime": AS_OF.isoformat(),
        },
    )


def _evidence(
    *,
    evidence_id: str,
    source_id: str,
    provider: str,
    title: str,
    published_at: datetime,
    excerpt: str,
    symbols: list[str],
) -> EvidenceItem:
    source = SourceItem(
        source_id=source_id,
        provider=provider,
        title=title,
        published_at=published_at,
        retrieved_at=AS_OF,
        excerpt=excerpt,
        raw_payload={"id": source_id},
        metadata={"symbols": symbols},
    )
    return EvidenceItem.from_source(source, run_id="run-1", evidence_id=evidence_id)
