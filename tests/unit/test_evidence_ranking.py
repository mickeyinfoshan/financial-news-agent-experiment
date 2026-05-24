from datetime import UTC, datetime

from financial_news_agent.answering.prompts import (
    PromptBuildContext,
    capped_excerpt,
    rank_evidence,
)
from financial_news_agent.evidence import filter_relevant_evidence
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
    assert ranked[0].score == 131.0
    assert ranked[0].ticker_match is True
    assert ranked[0].entity_match is True
    assert ranked[0].title_match is True
    assert ranked[0].recency_score == 18.0
    assert ranked[0].source_type_score == 5
    assert ranked[0].provider_diversity_score == 10.0
    assert ranked[0].information_quality_score == 3.0
    assert ranked[0].low_signal_penalty == 0.0


def test_evidence_ranking_prefers_substantive_detail_over_low_signal_headline() -> None:
    low_signal = _evidence(
        evidence_id="ev_001_low_signal",
        source_id="low-signal",
        provider="provider-a",
        title="Dow Jones Futures: Nvidia Stock Near Buy Points In Weekly Review",
        published_at=datetime(2026, 5, 21, tzinfo=UTC),
        excerpt="Dow Jones Futures: Nvidia Stock Near Buy Points In Weekly Review",
        symbols=["NVDA"],
    )
    substantive = _evidence(
        evidence_id="ev_002_substantive",
        source_id="substantive",
        provider="provider-b",
        title="Nvidia Q1 results show data-center revenue growth",
        published_at=datetime(2026, 5, 14, tzinfo=UTC),
        excerpt=(
            "Nvidia reported Q1 revenue growth with data-center demand, gross margin "
            "guidance, shipment capacity constraints, and export-control uncertainty. "
            "The report discussed consensus expectations, sales mix, profit outlook, "
            "and year-over-year growth of 45% across the requested window."
        ),
        symbols=["NVDA"],
    )

    ranked = rank_evidence(_context([low_signal, substantive]))

    assert [item.evidence.evidence_id for item in ranked[:2]] == [
        "ev_002_substantive",
        "ev_001_low_signal",
    ]
    assert ranked[0].information_quality_score > ranked[1].information_quality_score
    assert ranked[1].low_signal_penalty >= 14.0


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


def test_relevance_filter_drops_noisy_ticker_results() -> None:
    relevant = _evidence(
        evidence_id="ev_001_relevant",
        source_id="relevant",
        provider="finnhub",
        title="Tesla recall and India exit pressure valuation",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        excerpt="Tesla news focused on a recall and manufacturing-plan changes.",
        symbols=["TSLA"],
    )
    noisy = _evidence(
        evidence_id="ev_002_noisy",
        source_id="noisy",
        provider="finnhub",
        title="ELEKTROS gains momentum with lithium mining vision",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        excerpt="A microcap company discussed hard-rock lithium exploration.",
        symbols=["TSLA"],
    )

    report = filter_relevant_evidence(
        [noisy, relevant],
        entity_name="Tesla",
        tickers=["TSLA"],
        search_query="Tesla stock move today financial news",
    )

    assert [item.evidence_id for item in report.kept] == ["ev_001_relevant"]
    assert [item.evidence_id for item in report.dropped] == ["ev_002_noisy"]
    assert report.reasons_by_evidence_id["ev_002_noisy"]


def test_relevance_filter_does_not_keep_item_only_because_url_mentions_ticker() -> None:
    noisy = _evidence(
        evidence_id="ev_001_noisy_url",
        source_id="noisy-url",
        provider="finnhub",
        title="ELEKTROS gains momentum with lithium mining vision",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        excerpt="A microcap company discussed hard-rock lithium exploration.",
        symbols=["TSLA"],
        url="https://example.com/company-news?symbol=TSLA",
    )

    report = filter_relevant_evidence(
        [noisy],
        entity_name="Tesla",
        tickers=["TSLA"],
        search_query="Tesla stock move today financial news",
    )

    assert report.kept == []
    assert [item.evidence_id for item in report.dropped] == ["ev_001_noisy_url"]


def test_ticker_relevance_filter_does_not_keep_broad_search_query_terms() -> None:
    noisy = _evidence(
        evidence_id="ev_001_noisy_investors",
        source_id="noisy-investors",
        provider="finnhub",
        title="Microcap investors chase lithium mining momentum",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        excerpt="A small mining company discussed investor enthusiasm and EV patents.",
        symbols=["TSLA"],
    )

    report = filter_relevant_evidence(
        [noisy],
        entity_name="Tesla",
        tickers=["TSLA"],
        search_query="Tesla investors stock movement today EV patents",
    )

    assert report.kept == []
    assert [item.evidence_id for item in report.dropped] == ["ev_001_noisy_investors"]


def test_relevance_filter_keeps_industry_terms_and_drops_broad_market_noise() -> None:
    renewable = _evidence(
        evidence_id="ev_001_renewable",
        source_id="renewable",
        provider="marketaux",
        title="Renewable energy developers face financing pressure",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        excerpt="Solar and wind projects faced tighter financing.",
        symbols=[],
    )
    broad_market = _evidence(
        evidence_id="ev_002_market",
        source_id="market",
        provider="marketaux",
        title="US stock futures rise before holiday weekend",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        excerpt="Risk sentiment improved as broad market indexes climbed.",
        symbols=[],
    )

    report = filter_relevant_evidence(
        [renewable, broad_market],
        entity_name="renewable energy sector",
        tickers=[],
        search_query="renewable energy sector pressure financial news",
    )

    assert [item.evidence_id for item in report.kept] == ["ev_001_renewable"]
    assert [item.evidence_id for item in report.dropped] == ["ev_002_market"]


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
    url: str | None = None,
) -> EvidenceItem:
    source = SourceItem(
        source_id=source_id,
        provider=provider,
        title=title,
        url=url,
        published_at=published_at,
        retrieved_at=AS_OF,
        excerpt=excerpt,
        raw_payload={"id": source_id},
        metadata={"symbols": symbols},
    )
    return EvidenceItem.from_source(source, run_id="run-1", evidence_id=evidence_id)
