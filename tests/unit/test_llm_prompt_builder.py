import json
from datetime import UTC, datetime

from financial_news_agent.answering.prompts import (
    PromptBuildContext,
    PromptBuilderConfig,
    build_llm_prompt,
    prompt_template_hash,
)
from financial_news_agent.models import EvidenceItem, SourceItem

AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def test_prompt_builder_includes_schema_metadata_and_conflict_hints() -> None:
    raised = _evidence(
        evidence_id="ev_001_raised",
        source_id="raised",
        title="Nvidia raised supply outlook",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        excerpt=_long_excerpt("Nvidia raised supply expectations for NVDA accelerators."),
    )
    lowered = _evidence(
        evidence_id="ev_002_lowered",
        source_id="lowered",
        title="Nvidia lowered shipment assumptions",
        published_at=datetime(2026, 5, 19, tzinfo=UTC),
        excerpt=_long_excerpt("Nvidia lowered shipment assumptions for some markets."),
    )

    result = build_llm_prompt(_context([raised, lowered]))
    payload = json.loads(result.prompt)

    assert result.minimum_viable is True
    assert result.included_evidence_ids == ("ev_001_raised", "ev_002_lowered")
    assert payload["prompt_version"] == "llm_answer_v5"
    assert payload["response_format"] == "Return only a valid json object matching output_schema."
    assert len(prompt_template_hash()) == 64
    assert int(prompt_template_hash(), 16) >= 0
    assert payload["citation_format"] == "Use inline [evidence_id] markers exactly as provided."
    assert (
        payload["output_schema"]["answer_markdown"]
        == "theme-organized markdown answer following answer_shape"
    )
    assert payload["output_schema"]["supported_claims"] == [
        {
            "claim_text": "exact sentence copied from answer_markdown",
            "evidence_ids": ["evidence_id"],
        }
    ]
    assert (
        "The answer_markdown must synthesize what happened, the main storyline, why "
        "it matters, cautious future-impact or watch points, and evidence limits."
    ) in payload["answer_policy"]
    assert (
        "Frame the answer as the visible storyline in the supplied evidence. Prefer "
        "phrases like 'captured coverage points to' or 'the supplied evidence shows' "
        "when evidence is headline-level, thin, or incomplete."
    ) in payload["answer_policy"]
    assert (
        "Avoid broad dominance language such as 'dominated the month', 'the main "
        "thing was', or 'the central story was' unless multiple substantive evidence "
        "items directly support that scope."
    ) in payload["answer_policy"]
    assert (
        "Do not merely concatenate evidence items. A reader should learn the answer, "
        "not just see what articles were retrieved."
    ) in payload["answer_policy"]
    assert (
        "Prefer evidence records with higher information_quality_score and lower "
        "low_signal_penalty; use thin headline-only or watchlist-style items only as "
        "secondary context."
    ) in payload["answer_policy"]
    assert payload["answer_shape"] == [
        (
            "Write answer_markdown as a thematic financial-news answer, not a chronological "
            "timeline and not a list of article summaries."
        ),
        (
            "Start with a short bottom-line paragraph that names the main storyline in "
            "plain language, calibrated to the strength of the supplied evidence."
        ),
        (
            "Then use these sections in this order: What happened, Main storyline, "
            "Why it matters, What to watch, Evidence limits."
        ),
        (
            "Group evidence into themes. For each theme, explain what changed, why it "
            "matters, and which evidence supports it."
        ),
        (
            "Use dates only as supporting detail. Do not make the answer a sequence of "
            "dated bullet points."
        ),
        (
            "If evidence is weak, tangential, single-source, or narrow-window, say so in "
            "Evidence limits without turning the whole answer into a refusal."
        ),
    ]
    assert (
        "Every supported_claims claim_text must be copied verbatim from one "
        "factual sentence in answer_markdown."
    ) in payload["answer_policy"]
    assert (
        "For industry or sector questions, do not assume company-specific drivers, "
        "tickers, or market data unless those details appear in the supplied evidence."
    ) in payload["answer_policy"]
    assert payload["output_schema"]["caveats"] == ["brief uncited limitation string"]
    assert payload["caveat_policy"] == [
        "Use caveats only for brief evidence limitations or uncertainty notes.",
        "Return at most 3 caveats.",
        "Each caveat must be 200 characters or fewer.",
        (
            "Do not mention internal pipeline terms such as limited mode, quality checks, "
            "validation failure, deterministic checks, or route names."
        ),
        "Do not include [evidence_id] markers in caveats.",
        "Do not repeat citations from answer_markdown in caveats.",
    ]
    assert payload["omitted_evidence_count"] == 0
    assert "information_quality_score" in payload["evidence"][0]
    assert "low_signal_penalty" in payload["evidence"][0]
    assert "evidence_strength" in payload["evidence"][0]
    assert payload["answer_mode"] == "complete"
    assert payload["limited_reason"] is None
    assert payload["limited_stop_reason"] is None
    assert payload["possible_conflicts"] == [
        {
            "source_type": "news",
            "negative_cue": "lowered",
            "negative_evidence_ids": ["ev_002_lowered"],
            "positive_cue": "raised",
            "positive_evidence_ids": ["ev_001_raised"],
        }
    ]


def test_prompt_builder_records_omitted_evidence_when_truncated() -> None:
    first = _evidence(
        evidence_id="ev_001_first",
        source_id="first",
        title="Nvidia raised supply outlook",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        excerpt=_long_excerpt("Nvidia raised supply expectations for NVDA accelerators."),
    )
    second = _evidence(
        evidence_id="ev_002_second",
        source_id="second",
        title="Nvidia software update",
        published_at=datetime(2026, 5, 18, tzinfo=UTC),
        excerpt=_long_excerpt("Nvidia software demand stayed in focus for enterprises."),
    )

    result = build_llm_prompt(
        _context([first, second]),
        PromptBuilderConfig(max_excerpt_chars=250, max_evidence_chars=300),
    )
    payload = json.loads(result.prompt)

    assert result.included_evidence_ids == ("ev_001_first",)
    assert result.omitted_evidence_ids == ("ev_002_second",)
    assert result.warnings[0].code == "llm_evidence_truncated"
    assert payload["omitted_evidence_count"] == 1
    assert payload["omitted_evidence_ids"] == ["ev_002_second"]
    assert payload["truncation_reason"] == "max_evidence_chars"


def test_prompt_builder_includes_limited_answer_mode_metadata() -> None:
    evidence = _evidence(
        evidence_id="ev_001_limited",
        source_id="limited",
        title="Nvidia raised supply outlook",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        excerpt=_long_excerpt("Nvidia raised supply expectations for NVDA accelerators."),
    )

    result = build_llm_prompt(
        PromptBuildContext(
            question="Should I buy Nvidia now?",
            entity_name="Nvidia",
            tickers=["NVDA"],
            minimum_evidence_count=1,
            evidence=[evidence],
            plan_metadata={
                "answer_mode": "limited",
                "limited_reason": "the question asks for investment advice",
                "limited_stop_reason": "investment_advice_guard",
                "search_start_datetime": "2026-05-11T00:00:00+00:00",
                "search_end_datetime": AS_OF.isoformat(),
            },
        )
    )
    payload = json.loads(result.prompt)

    assert payload["answer_mode"] == "limited"
    assert payload["limited_reason"] == "the question asks for investment advice"
    assert payload["limited_stop_reason"] == "investment_advice_guard"


def test_prompt_builder_marks_non_viable_when_minimum_evidence_is_missing() -> None:
    evidence = _evidence(
        evidence_id="ev_001_short",
        source_id="short",
        title="Nvidia brief",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        excerpt="Nvidia update.",
    )

    result = build_llm_prompt(_context([evidence]))

    assert result.minimum_viable is False
    assert (
        result.minimum_viable_reason
        == "ranked prompt did not include enough evidence excerpt text"
    )


def test_prompt_builder_accepts_representative_industry_terms() -> None:
    evidence = [
        _evidence(
            evidence_id="ev_001_solar",
            source_id="solar",
            title="First Solar project timing weighs on clean energy developers",
            published_at=datetime(2026, 5, 20, tzinfo=UTC),
            excerpt=_long_excerpt(
                "First Solar said project timing and clean energy policy uncertainty "
                "affected developer demand."
            ),
        ),
        _evidence(
            evidence_id="ev_002_inventory",
            source_id="inventory",
            title="SolarEdge inventory concerns pressure solar equipment suppliers",
            published_at=datetime(2026, 5, 18, tzinfo=UTC),
            excerpt=_long_excerpt(
                "SolarEdge commentary pointed to solar inventory concerns and "
                "equipment demand pressure."
            ),
        ),
        _evidence(
            evidence_id="ev_003_wind",
            source_id="wind",
            title="Wind developers face utility interconnection delays",
            published_at=datetime(2026, 5, 16, tzinfo=UTC),
            excerpt=_long_excerpt(
                "Wind developers described delayed interconnection approvals and "
                "project-cost uncertainty."
            ),
        ),
    ]

    result = build_llm_prompt(
        PromptBuildContext(
            question="Why is the renewable energy sector under pressure?",
            entity_name="renewable energy sector",
            tickers=[],
            minimum_evidence_count=3,
            evidence=evidence,
            plan_metadata={
                "industry_expansion_terms": [
                    "solar",
                    "clean energy",
                    "wind",
                    "First Solar",
                    "SolarEdge",
                ],
                "search_start_datetime": "2026-04-21T00:00:00+00:00",
                "search_end_datetime": AS_OF.isoformat(),
            },
        )
    )
    payload = json.loads(result.prompt)

    assert result.minimum_viable is True
    assert result.included_evidence_ids == (
        "ev_001_solar",
        "ev_002_inventory",
        "ev_003_wind",
    )
    assert any(item["entity_match"] for item in payload["evidence"])


def test_prompt_builder_does_not_treat_generic_no_ticker_entity_as_industry_match() -> None:
    evidence = _evidence(
        evidence_id="ev_001_microcap",
        source_id="microcap",
        title="Microcap market report discusses speculative trading",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        excerpt=_long_excerpt(
            "A microcap market report discussed speculative trading volume."
        ),
    )

    result = build_llm_prompt(
        PromptBuildContext(
            question="What is the hidden reason this obscure microcap will double?",
            entity_name="obscure microcap",
            tickers=[],
            minimum_evidence_count=1,
            evidence=[evidence],
            plan_metadata={
                "search_start_datetime": "2026-04-21T00:00:00+00:00",
                "search_end_datetime": AS_OF.isoformat(),
            },
        )
    )

    assert result.minimum_viable is False
    assert (
        result.minimum_viable_reason
        == "ranked prompt did not include news evidence matching the planned ticker/entity"
    )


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
    title: str,
    published_at: datetime,
    excerpt: str,
) -> EvidenceItem:
    source = SourceItem(
        source_id=source_id,
        provider="fixture",
        title=title,
        published_at=published_at,
        retrieved_at=AS_OF,
        excerpt=excerpt,
        raw_payload={"id": source_id},
        metadata={"symbols": ["NVDA"]},
    )
    return EvidenceItem.from_source(source, run_id="run-1", evidence_id=evidence_id)


def _long_excerpt(seed: str) -> str:
    return (
        f"{seed} Nvidia also discussed cloud demand, software adoption, margins, "
        "competition, and export-control uncertainty across the requested window. "
        "The fixture text is intentionally long enough to satisfy prompt viability. "
        "It remains deterministic for offline tests and contains the planned ticker NVDA."
    )
