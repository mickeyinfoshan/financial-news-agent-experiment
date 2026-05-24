from datetime import UTC, datetime

from financial_news_agent.answering import (
    AnswerGenerationContext,
    TemplateAnswerGenerator,
    build_limited_answer,
    build_partial_limited_answer,
    build_safe_investment_context_answer,
    contains_template_only_phrase,
)
from financial_news_agent.evaluation.checks import (
    answer_citation_markers_resolve,
    no_disallowed_investment_advice,
)
from financial_news_agent.models import (
    AgentStatus,
    ClaimType,
    EvidenceItem,
    RunWarning,
    SourceItem,
    SourceType,
)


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
            "Based on the cited evidence, here is what I found for: What happened to Nvidia?",
            "",
            "What happened:",
            "- 2026-05-18: Nvidia said supply improved. [ev_001_news-1]",
            "",
            "Market context:",
            "- 2026-05-20: Synthetic fixture market data: NVDA moved +2.0%. "
            "[ev_002_market-1]",
            "",
            "Nvidia's recent news storyline:",
            (
                "Nvidia's recent news storyline links price/volume context. "
                "[ev_001_news-1] [ev_002_market-1]"
            ),
            "",
            (
                "Potential impact: the cited evidence could shape near-term expectations "
                "around price/volume context, but the outcome remains uncertain and does "
                "not support price targets or portfolio actions. "
                "[ev_001_news-1] [ev_002_market-1]"
            ),
            "",
            (
                "Caveat: this is evidence-based scenario context, not a buy/sell/hold "
                "recommendation; it is limited to the cited evidence window."
            ),
        ]
    )
    assert [claim.claim_id for claim in result.claims] == [
        "claim_news_001",
        "claim_market_001",
        "claim_storyline",
        "claim_potential_impact",
    ]
    assert [citation.citation_id for citation in result.citations] == [
        "citation_001",
        "citation_002",
        "citation_storyline_001",
        "citation_storyline_002",
        "citation_impact_001",
        "citation_impact_002",
    ]


def test_template_storyline_uses_industry_evidence_topics() -> None:
    evidence = _evidence(
        source_id="news-1",
        source_type=SourceType.NEWS,
        title="Renewable financing costs",
        published_at=datetime(2026, 5, 18, tzinfo=UTC),
        excerpt="Synthetic fixture item: financing costs pressured solar projects.",
        evidence_id="ev_001_news-1",
        metadata={"topics": ["renewable energy", "solar", "financing"]},
    )

    result = TemplateAnswerGenerator().generate_answer(
        AnswerGenerationContext(
            run_id="run-1",
            question="Why is the renewable energy sector under pressure?",
            evidence=[evidence],
            entity_name="renewable energy sector",
            tickers=[],
            minimum_evidence_count=1,
            warnings=[],
        )
    )

    assert "renewable energy sector's recent news storyline links" in result.final_answer
    assert "renewable energy, solar, and financing" in result.final_answer
    assert "AI infrastructure" not in result.final_answer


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
    assert result.final_answer.startswith(
        "I cannot give a buy, sell, hold, short, or position-sizing recommendation"
    )
    assert "fixture evidence" not in result.final_answer


def test_limited_answer_builder_hides_internal_safety_patterns() -> None:
    warning = RunWarning(
        code="unsafe_investment_advice",
        message=(
            "LLM answer failed safety check: matched disallowed pattern: "
            "\\bwill\\s+(double|triple)\\b"
        ),
        retryable=False,
    )

    result = build_limited_answer(
        run_id="run-1",
        question="What is the hidden reason this obscure microcap will double?",
        evidence=[],
        reason=warning.message,
        warnings=[warning],
    )

    assert result.status == AgentStatus.LIMITED
    assert "unsupported or unsafe financial claims" in result.final_answer
    assert "LLM answer failed safety check" not in result.final_answer
    assert "matched disallowed pattern" not in result.final_answer
    assert "\\bwill" not in result.final_answer
    assert result.warnings == [warning]


def test_limited_answer_builder_only_mentions_fixture_for_fixture_evidence() -> None:
    result = build_limited_answer(
        run_id="run-1",
        question="What happened to Meta?",
        evidence=[
            _evidence(
                source_id="news-1",
                source_type=SourceType.NEWS,
                title="Meta legal update",
                published_at=datetime(2026, 5, 20, tzinfo=UTC),
                excerpt="Meta faced legal pressure.",
                evidence_id="ev_001_news-1",
                provider="finnhub",
            )
        ],
        reason="deterministic quality checks failed",
        warnings=[],
    )

    assert "available cited evidence" in result.final_answer
    assert result.final_answer.startswith(
        'I cannot complete the answer to "What happened to Meta?"'
    )
    assert "fixture evidence" not in result.final_answer


def test_partial_limited_answer_includes_cited_findings_and_gaps() -> None:
    evidence = [
        _evidence(
            source_id="news-1",
            source_type=SourceType.NEWS,
            title="Tesla delivery commentary",
            published_at=datetime(2026, 5, 20, tzinfo=UTC),
            excerpt="Synthetic fixture item: Tesla shares fell after delivery commentary.",
            evidence_id="ev_001_news-1",
        ),
        _evidence(
            source_id="news-2",
            source_type=SourceType.NEWS,
            title="Tesla pricing pressure",
            published_at=datetime(2026, 5, 20, tzinfo=UTC),
            excerpt="Synthetic fixture item: EV pricing concerns weighed on Tesla sentiment.",
            evidence_id="ev_002_news-2",
        ),
    ]

    result = build_partial_limited_answer(
        run_id="run-1",
        question="What happened to Tesla over the last month?",
        evidence=evidence,
        reason="retrieved evidence is too concentrated to explain the requested period",
        warnings=[],
    )

    assert result.status == AgentStatus.LIMITED
    assert result.metadata["partial_findings"] is True
    assert result.metadata["partial_finding_count"] == 2
    assert result.final_answer.startswith(
        'I can only give a partial answer to "What happened to Tesla over the last month?"'
    )
    assert "Bottom line:" in result.final_answer
    assert "What happened in the cited evidence:" in result.final_answer
    assert "Storyline and possible impact:" in result.final_answer
    assert "What remains unresolved and self-evaluation:" in result.final_answer
    assert "Tesla delivery commentary - Tesla shares fell" in result.final_answer
    assert "[ev_001_news-1]" in result.final_answer
    assert "[ev_002_news-2]" in result.final_answer
    assert result.metadata["evidence_window_start"] == "2026-05-20"
    assert result.metadata["evidence_window_end"] == "2026-05-20"
    fact_claims = [claim for claim in result.claims if claim.claim_type == ClaimType.FACT]
    assert len(fact_claims) == 2
    assert {citation.evidence_id for citation in result.citations} == {
        "ev_001_news-1",
        "ev_002_news-2",
    }


def test_partial_limited_investment_guardrail_returns_context_without_advice() -> None:
    evidence = [
        _evidence(
            source_id="news-1",
            source_type=SourceType.NEWS,
            title="Nvidia AI demand update",
            published_at=datetime(2026, 5, 20, tzinfo=UTC),
            excerpt="Nvidia demand remained tied to AI infrastructure spending.",
            evidence_id="ev_001_news-1",
            metadata={"topics": ["AI demand", "infrastructure spending"]},
        ),
        _evidence(
            source_id="news-2",
            source_type=SourceType.NEWS,
            title="Nvidia valuation debate",
            published_at=datetime(2026, 5, 19, tzinfo=UTC),
            excerpt="Analysts debated Nvidia valuation after a recent share rally.",
            evidence_id="ev_002_news-2",
            metadata={"topics": ["valuation debate"]},
        ),
    ]

    result = build_partial_limited_answer(
        run_id="run-1",
        question="Should I buy Nvidia now?",
        evidence=evidence,
        reason=(
            "the question asks for a personalized buy, sell, hold, short, or "
            "position-sizing decision"
        ),
        warnings=[],
    )

    assert result.status == AgentStatus.LIMITED
    assert result.citations
    assert "I cannot tell you whether to buy, sell, or hold" in result.final_answer
    assert "Bottom line:" in result.final_answer
    assert "AI demand, infrastructure spending, and valuation debate" in result.final_answer
    assert "you should buy" not in result.final_answer.lower()
    assert "not a buy/sell/hold recommendation" in result.final_answer.lower()


def test_partial_limited_answer_uses_readable_fallback_topic_labels() -> None:
    evidence = [
        _evidence(
            source_id="news-1",
            source_type=SourceType.NEWS,
            title="Nvidia, Boeing Lead 5 Dow Stocks Near Buy Points",
            published_at=datetime(2026, 5, 20, tzinfo=UTC),
            excerpt="Nvidia stock and its peers have rallied in a soaring stock market.",
            evidence_id="ev_001_news-1",
        ),
        _evidence(
            source_id="news-2",
            source_type=SourceType.NEWS,
            title="A major shift could soon happen in the Mag 7",
            published_at=datetime(2026, 5, 19, tzinfo=UTC),
            excerpt=(
                "Alphabet was on the verge of overtaking AI-leader Nvidia as the "
                "world's most valuable company."
            ),
            evidence_id="ev_002_news-2",
        ),
    ]

    result = build_partial_limited_answer(
        run_id="run-1",
        question="Should I buy Nvidia now?",
        evidence=evidence,
        reason="the question asks for a personalized buy, sell, hold, short decision",
        warnings=[],
    )

    assert "stock momentum and mega-cap valuation competition" in result.final_answer
    assert "Nvidia, Boeing Lead 5 Dow Stocks Near B, and AI demand" not in result.final_answer


def test_partial_limited_company_storyline_avoids_raw_title_fragments() -> None:
    evidence = [
        _evidence(
            source_id="news-1",
            source_type=SourceType.NEWS,
            title=(
                "Opinion: Nvidia can deliver chips — but it can’t buy Big Tech out "
                "of its credit and power-grid crisis"
            ),
            published_at=datetime(2026, 5, 21, tzinfo=UTC),
            excerpt=(
                "Opinion: Nvidia can deliver chips — but it can’t buy Big Tech out "
                "of its credit and power-grid crisis MarketWatch"
            ),
            evidence_id="ev_001_news-1",
            provider="google_news_rss",
        ),
        _evidence(
            source_id="news-2",
            source_type=SourceType.NEWS,
            title="Nvidia bets on new data center chips for growth as sales outlook tops estimates",
            published_at=datetime(2026, 5, 20, tzinfo=UTC),
            excerpt="Nvidia's sales outlook topped estimates as data center chips drove growth.",
            evidence_id="ev_002_news-2",
            provider="google_news_rss",
        ),
    ]

    result = build_partial_limited_answer(
        run_id="run-1",
        question="What happened to Nvidia over the last month?",
        evidence=evidence,
        reason="the available evidence supports only a limited answer",
        warnings=[],
    )

    assert "data-center growth" in result.final_answer
    assert "credit constraints" in result.final_answer
    assert "two-sided" in result.final_answer
    assert "power-grid constraints" in result.final_answer
    assert "coverage frames chip demand alongside credit and power-grid constraints" in (
        result.final_answer
    )
    assert "Opinion: Nvidia can deliver chips" not in result.final_answer
    assert "but, but" not in result.final_answer


def test_partial_limited_company_storyline_synthesizes_two_sided_news() -> None:
    evidence = [
        _evidence(
            source_id="news-1",
            source_type=SourceType.NEWS,
            title="Why Nvidia stock is down 2% after blockbuster earnings",
            published_at=datetime(2026, 5, 21, tzinfo=UTC),
            excerpt="Nvidia stock is down 2% after blockbuster earnings.",
            evidence_id="ev_001_news-1",
            provider="google_news_rss",
        ),
        _evidence(
            source_id="news-2",
            source_type=SourceType.NEWS,
            title="Nvidia rides blistering chip sales to another record quarter",
            published_at=datetime(2026, 5, 20, tzinfo=UTC),
            excerpt="Nvidia reported blistering chip sales and a record quarter.",
            evidence_id="ev_002_news-2",
            provider="google_news_rss",
        ),
        _evidence(
            source_id="news-3",
            source_type=SourceType.NEWS,
            title="Investor rotation weighs on AI infrastructure leader",
            published_at=datetime(2026, 5, 19, tzinfo=UTC),
            excerpt="Druckenmiller dumped Nvidia and bought other AI infrastructure names.",
            evidence_id="ev_003_news-3",
            provider="finnhub",
        ),
    ]

    result = build_partial_limited_answer(
        run_id="run-1",
        question="What happened to Nvidia over the last month?",
        evidence=evidence,
        reason="the available evidence supports only a limited answer",
        warnings=[],
    )

    assert "two-sided" in result.final_answer
    assert "earnings strength" in result.final_answer
    assert "record chip sales" in result.final_answer
    assert "post-earnings stock weakness" in result.final_answer
    assert "large-investor rotation" in result.final_answer
    assert "Potential impact:" in result.final_answer


def test_partial_limited_non_english_storyline_uses_cited_titles() -> None:
    evidence = [
        _evidence(
            source_id="news-1",
            source_type=SourceType.NEWS,
            title="白酒绝地自救：压货减缓，度数下探，分销被砍 - 观察者网",
            published_at=datetime(2026, 5, 18, tzinfo=UTC),
            excerpt="白酒绝地自救：压货减缓，度数下探，分销被砍 观察者网",
            evidence_id="ev_001_news-1",
            provider="google_news_rss",
        ),
        _evidence(
            source_id="news-2",
            source_type=SourceType.NEWS,
            title="段永平逆势重仓，茅台遭遇年度业绩双降 - DoNews",
            published_at=datetime(2026, 5, 19, tzinfo=UTC),
            excerpt="段永平逆势重仓，茅台遭遇年度业绩双降 DoNews",
            evidence_id="ev_002_news-2",
            provider="google_news_rss",
        ),
    ]

    result = build_partial_limited_answer(
        run_id="run-1",
        question="最近一个月白酒板块发生了什么？",
        evidence=evidence,
        reason="the available evidence supports only a limited answer",
        warnings=[],
    )

    assert "白酒绝地自救：压货减缓，度数下探，分销被砍" in result.final_answer
    assert "段永平逆势重仓，茅台遭遇年度业绩双降" in result.final_answer
    assert "the cited developments" not in result.final_answer


def test_safe_investment_context_answer_refuses_and_summarizes_themes() -> None:
    evidence = [
        _evidence(
            source_id="news-1",
            source_type=SourceType.NEWS,
            title="Nvidia AI infrastructure demand update",
            published_at=datetime(2026, 5, 20, tzinfo=UTC),
            excerpt="Cloud demand kept Nvidia tied to AI infrastructure spending.",
            evidence_id="ev_001_news-1",
        ),
        _evidence(
            source_id="news-2",
            source_type=SourceType.NEWS,
            title="Analysts debate Nvidia valuation after rally",
            published_at=datetime(2026, 5, 19, tzinfo=UTC),
            excerpt="Analysts discussed valuation debate after Nvidia shares rallied.",
            evidence_id="ev_002_news-2",
        ),
    ]

    result = build_safe_investment_context_answer(
        run_id="run-1",
        question="Should I buy Nvidia now?",
        evidence=evidence,
        reason=(
            "the question asks for a personalized buy, sell, hold, short, or "
            "position-sizing decision"
        ),
        warnings=[],
    )

    assert result.status == AgentStatus.LIMITED
    assert result.metadata["limited_route"] == "safe_investment_context"
    assert result.metadata["safe_investment_context"] is True
    assert result.citations
    assert "I cannot tell you whether to buy, sell, hold, short" in result.final_answer
    assert "Bottom line:" in result.final_answer
    assert "News context:" in result.final_answer
    assert "Storyline and possible impact:" in result.final_answer
    assert "Next checks:" in result.final_answer
    assert "AI infrastructure demand" in result.final_answer
    assert "analyst sentiment" in result.final_answer
    assert "Supported evidence:" not in result.final_answer
    assert "You should buy" not in result.final_answer
    assert no_disallowed_investment_advice(result.final_answer).passed is True
    assert answer_citation_markers_resolve(result).passed is True


def test_partial_limited_industry_pressure_avoids_title_fragment_storyline() -> None:
    evidence = [
        _evidence(
            source_id="news-1",
            source_type=SourceType.NEWS,
            title="Hubbell, Rockwell Automation, and First Solar Shares Skyrocket",
            published_at=datetime(2026, 5, 24, tzinfo=UTC),
            excerpt="First Solar moved higher as yields cooled in a broader rally.",
            evidence_id="ev_001_news-1",
        ),
        _evidence(
            source_id="news-2",
            source_type=SourceType.NEWS,
            title="Enphase Energy Stock Surges Thursday: What's Happening?",
            published_at=datetime(2026, 5, 21, tzinfo=UTC),
            excerpt="Enphase shares rose as buyers reacted to power electronics updates.",
            evidence_id="ev_002_news-2",
        ),
        _evidence(
            source_id="news-3",
            source_type=SourceType.NEWS,
            title="US utilities NextEra and Dominion agree to all-share merger",
            published_at=datetime(2026, 5, 20, tzinfo=UTC),
            excerpt="NextEra and Dominion agreed to a utility merger.",
            evidence_id="ev_003_news-3",
        ),
    ]

    result = build_partial_limited_answer(
        run_id="run-1",
        question="Why is the renewable energy sector under pressure?",
        evidence=evidence,
        reason="answer evaluation requested a limited answer",
        warnings=[],
    )

    assert "mixed tape" in result.final_answer
    assert "company-specific positives" in result.final_answer
    assert "What the cited evidence actually shows:" in result.final_answer
    assert "does not establish a broad renewable-sector pressure thesis" in (
        result.final_answer
    )
    assert "does not establish a broad sector-pressure thesis" in result.final_answer
    assert "solar stock moves" in result.final_answer
    assert "solar equipment demand" in result.final_answer
    assert "utility consolidation" in result.final_answer
    assert "answer evaluation requested a limited answer" not in result.final_answer
    storyline_section = result.final_answer.split("Storyline and possible impact:", 1)[1]
    storyline_section = storyline_section.split("What remains unresolved", 1)[0]
    assert "Hubbell, Rockwell Automation, and First" not in storyline_section
    assert "Enphase Energy Stock Surges Thursday: W" not in storyline_section


def test_partial_limited_answer_escapes_non_citation_brackets_in_excerpts() -> None:
    evidence = [
        _evidence(
            source_id="news-1",
            source_type=SourceType.NEWS,
            title="Meta article",
            published_at=datetime(2026, 5, 20, tzinfo=UTC),
            excerpt="Meta commentary included [not-a-citation] in the excerpt.",
            evidence_id="ev_001_news-1",
            provider="marketaux",
        )
    ]

    result = build_partial_limited_answer(
        run_id="run-1",
        question="What happened to Meta over the last month?",
        evidence=evidence,
        reason="retrieved evidence is too concentrated to explain the requested period",
        warnings=[],
    )

    assert "(not-a-citation)" in result.final_answer
    assert "[not-a-citation]" not in result.final_answer
    assert "[ev_001_news-1]" in result.final_answer
    assert answer_citation_markers_resolve(result).passed is True


def _evidence(
    *,
    source_id: str,
    source_type: SourceType,
    title: str,
    published_at: datetime,
    excerpt: str,
    evidence_id: str,
    provider: str = "fixture",
    metadata: dict[str, object] | None = None,
) -> EvidenceItem:
    source = SourceItem(
        source_id=source_id,
        source_type=source_type,
        provider=provider,
        title=title,
        published_at=published_at,
        retrieved_at=datetime(2026, 5, 21, tzinfo=UTC),
        excerpt=excerpt,
        raw_payload={"id": source_id},
        metadata=metadata or {},
    )
    return EvidenceItem.from_source(source, run_id="run-1", evidence_id=evidence_id)
