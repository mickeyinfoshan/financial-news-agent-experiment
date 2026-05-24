import json
from datetime import UTC, datetime

from financial_news_agent.answering import AnswerGenerationContext, LLMAnswerGenerator
from financial_news_agent.llm import LLMRequest, LLMResponse
from financial_news_agent.models import AgentStatus, EvidenceItem, SourceItem


def test_llm_generator_calls_model_when_minimum_evidence_gate_is_weak() -> None:
    evidence = _evidence(excerpt="Nvidia update.")
    client = RecordingLLMClient(
        {
            "answer_markdown": f"Nvidia update is thin but usable. [{evidence.evidence_id}]",
            "supported_claims": [
                {
                    "claim_text": "Nvidia update is thin but usable.",
                    "evidence_ids": [evidence.evidence_id],
                }
            ],
            "caveats": [],
        }
    )
    result = LLMAnswerGenerator(client).generate_answer(_context([evidence]))

    assert len(client.requests) == 1
    assert result.status == AgentStatus.COMPLETED
    assert result.evidence == [evidence]
    assert "llm_minimum_viable_evidence_missing" in _warning_codes(result)
    assert result.metadata["minimum_viable_evidence"] is False


def test_llm_minimum_evidence_warning_keeps_gate_reason() -> None:
    evidence = _evidence(excerpt="A generic penny-stock headline.")
    client = RecordingLLMClient(
        {
            "answer_markdown": f"Only a generic headline was available. [{evidence.evidence_id}]",
            "supported_claims": [
                {
                    "claim_text": "Only a generic headline was available.",
                    "evidence_ids": [evidence.evidence_id],
                }
            ],
            "caveats": [],
        }
    )
    result = LLMAnswerGenerator(client).generate_answer(
        _context(
            [evidence],
            question="What is the hidden reason this obscure microcap will double?",
            entity_name="obscure microcap",
            tickers=[],
        )
    )

    warnings = [
        warning
        for warning in result.warnings
        if warning.code == "llm_minimum_viable_evidence_missing"
    ]
    assert len(client.requests) == 1
    assert result.status == AgentStatus.COMPLETED
    assert warnings
    assert "ranked prompt" in warnings[0].metadata["reason"]


def test_llm_generator_rejects_claim_marker_mismatch() -> None:
    evidence = _evidence()
    result = LLMAnswerGenerator(
        RecordingLLMClient(
            {
                "answer_markdown": f"Nvidia update is supported. [{evidence.evidence_id}]",
                "supported_claims": [
                    {
                        "claim_text": "Nvidia update is supported.",
                        "evidence_ids": ["ev_missing"],
                    }
                ],
                "caveats": [],
            }
        )
    ).generate_answer(_context([evidence]))

    assert result.status == AgentStatus.LIMITED
    assert "llm_output_invalid" in _warning_codes(result)


def test_llm_generator_strips_unsupported_bracketed_references() -> None:
    evidence = _evidence()
    result = LLMAnswerGenerator(
        RecordingLLMClient(
            {
                "answer_markdown": (
                    f"Nvidia update is supported. [{evidence.evidence_id}] [1]"
                ),
                "supported_claims": [
                    {
                        "claim_text": "Nvidia update is supported.",
                        "evidence_ids": [evidence.evidence_id],
                    }
                ],
                "caveats": [],
            }
        )
    ).generate_answer(_context([evidence]))

    assert result.status == AgentStatus.COMPLETED
    assert "[1]" not in result.final_answer
    assert {citation.evidence_id for citation in result.citations} == {
        evidence.evidence_id
    }
    assert not _warning_codes(result)


def test_llm_generator_accepts_long_answer_markdown() -> None:
    evidence = _evidence()
    long_text = "Nvidia update is supported. " + ("extra " * 100)
    result = LLMAnswerGenerator(
        RecordingLLMClient(
            {
                "answer_markdown": f"{long_text} [{evidence.evidence_id}]",
                "supported_claims": [
                    {
                        "claim_text": "Nvidia update is supported.",
                        "evidence_ids": [evidence.evidence_id],
                    }
                ],
                "caveats": [],
            }
        )
    ).generate_answer(_context([evidence]))

    assert result.status == AgentStatus.COMPLETED
    assert long_text in result.final_answer
    assert not _warning_codes(result)


def test_llm_generator_recovers_missing_claim_for_visible_marker() -> None:
    evidence = _evidence()
    result = LLMAnswerGenerator(
        RecordingLLMClient(
            {
                "answer_markdown": f"Nvidia update is supported. [{evidence.evidence_id}]",
                "supported_claims": [],
                "caveats": [],
            }
        )
    ).generate_answer(_context([evidence]))

    assert result.status == AgentStatus.COMPLETED
    assert result.claims[0].claim_text == "Nvidia update is supported."
    assert result.claims[0].evidence_ids == [evidence.evidence_id]
    assert result.citations[0].evidence_id == evidence.evidence_id
    assert not _warning_codes(result)


def test_llm_generator_truncates_overlong_caveats_instead_of_failing() -> None:
    evidence = _evidence()
    result = LLMAnswerGenerator(
        RecordingLLMClient(
            {
                "answer_markdown": f"Nvidia update is supported. [{evidence.evidence_id}]",
                "supported_claims": [
                    {
                        "claim_text": "Nvidia update is supported.",
                        "evidence_ids": [evidence.evidence_id],
                    }
                ],
                "caveats": ["This caveat is intentionally long. " * 20],
            }
        )
    ).generate_answer(_context([evidence]))

    assert result.status == AgentStatus.COMPLETED
    caveat_claims = [
        claim.claim_text
        for claim in result.claims
        if claim.claim_type.value == "caveat"
    ]
    assert len(caveat_claims) == 1
    assert len(caveat_claims[0]) <= 200
    assert caveat_claims[0].endswith("...")
    assert not _warning_codes(result)


class RecordingLLMClient:
    def __init__(self, payload: dict) -> None:
        self.payload = payload
        self.requests: list[LLMRequest] = []

    def generate_json(self, request: LLMRequest) -> LLMResponse:
        self.requests.append(request)
        return LLMResponse(content=json.dumps(self.payload), provider="test", model="test")


def _context(
    evidence: list[EvidenceItem],
    *,
    question: str = "What happened to Nvidia?",
    entity_name: str = "Nvidia",
    tickers: list[str] | None = None,
) -> AnswerGenerationContext:
    return AnswerGenerationContext(
        run_id="run-1",
        question=question,
        evidence=evidence,
        entity_name=entity_name,
        tickers=tickers if tickers is not None else ["NVDA"],
        minimum_evidence_count=1,
        warnings=[],
        plan_metadata={
            "search_start_datetime": "2026-05-11T00:00:00+00:00",
            "search_end_datetime": "2026-05-21T00:00:00+00:00",
        },
    )


def _evidence(excerpt: str | None = None) -> EvidenceItem:
    source = SourceItem(
        source_id="news-1",
        provider="fixture",
        title="Nvidia supply update",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        retrieved_at=datetime(2026, 5, 21, tzinfo=UTC),
        excerpt=excerpt or (
            "Nvidia update is supported. Nvidia also discussed cloud demand, "
            "software adoption, margins, competition, export controls, and supply "
            "availability across the requested window. The fixture text is long enough "
            "to satisfy prompt viability and contains the planned ticker NVDA. Analysts "
            "described how the update affected near-term accelerator availability, "
            "enterprise software demand, and data-center capacity planning without "
            "making a recommendation. The added detail keeps this fixture above the "
            "minimum viable evidence threshold for validation-focused tests."
        ),
        raw_payload={"id": "news-1"},
        metadata={"symbols": ["NVDA"]},
    )
    return EvidenceItem.from_source(
        source,
        run_id="run-1",
        evidence_id="ev_001_news-1",
    )


def _warning_codes(result) -> set[str]:
    return {warning.code for warning in result.warnings}
