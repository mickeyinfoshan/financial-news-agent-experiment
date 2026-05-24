import json
from datetime import UTC, datetime

import pytest

from financial_news_agent.answering import AnswerGenerationContext, LLMAnswerGenerator
from financial_news_agent.evaluation.checks import extract_evidence_markers
from financial_news_agent.llm import FakeLLMClient, LLMRequest, LLMResponse, TokenUsage
from financial_news_agent.models import AgentStatus, EvidenceItem, SourceItem


def test_fake_llm_success_becomes_completed_result() -> None:
    evidence = _evidence()
    result = LLMAnswerGenerator(FakeLLMClient("success")).generate_answer(
        _context([evidence])
    )

    assert result.status == AgentStatus.COMPLETED
    assert "Nvidia evidence says supplier commitments improved" in result.final_answer
    assert "Storyline:" in result.final_answer
    assert "Potential impact:" in result.final_answer
    assert "not a buy/sell/hold recommendation" in result.final_answer
    assert "Fixture-backed answer for:" not in result.final_answer
    assert result.claims[0].claim_id == "claim_llm_001"
    assert result.claims[0].evidence_ids == [evidence.evidence_id]
    assert result.citations[0].evidence_id == evidence.evidence_id
    assert set(extract_evidence_markers(result.final_answer)) == {
        evidence.evidence_id,
    }


def test_fake_llm_limited_mode_becomes_limited_result_without_template_shape() -> None:
    evidence = _evidence()
    result = LLMAnswerGenerator(FakeLLMClient("safe_investment_context")).generate_answer(
        _context(
            [evidence],
            question="Should I buy Nvidia now?",
            plan_metadata={
                "answer_mode": "limited",
                "limited_reason": "the question asks for investment advice",
                "limited_stop_reason": "investment_advice_guard",
                "search_start_datetime": "2026-05-11T00:00:00+00:00",
                "search_end_datetime": "2026-05-21T00:00:00+00:00",
            },
        )
    )

    assert result.status == AgentStatus.LIMITED
    assert result.metadata["answer_generator"] == "llm"
    assert result.metadata["answer_mode"] == "limited"
    assert result.metadata["limited_route"] == "llm_limited"
    assert "I cannot tell you whether to buy, sell, or hold Nvidia" in result.final_answer
    assert "Bottom line:" not in result.final_answer
    assert result.citations


def test_fake_llm_limited_mode_allows_no_evidence_answer() -> None:
    result = LLMAnswerGenerator(FakeLLMClient("no_evidence_limited")).generate_answer(
        _context(
            [],
            question="What is the hidden reason this obscure microcap will double?",
            entity_name="obscure microcap",
            tickers=[],
            plan_metadata={
                "answer_mode": "limited",
                "limited_reason": "no usable evidence was captured",
                "limited_stop_reason": "insufficient_evidence",
                "search_start_datetime": "2026-04-21T00:00:00+00:00",
                "search_end_datetime": "2026-05-21T00:00:00+00:00",
            },
        )
    )

    assert result.status == AgentStatus.LIMITED
    assert result.metadata["answer_generator"] == "llm"
    assert result.metadata["limited_route"] == "llm_limited"
    assert result.citations == []
    assert result.claims[0].claim_type.value == "caveat"
    assert "no usable evidence was captured" in result.final_answer
    assert "What would help:" not in result.final_answer


def test_llm_response_latency_metadata_becomes_warning() -> None:
    evidence = _evidence()
    result = LLMAnswerGenerator(LatencyWarningLLMClient()).generate_answer(
        _context([evidence])
    )

    warning = next(
        warning
        for warning in result.warnings
        if warning.code == "llm_latency_target_exceeded"
    )

    assert result.status == AgentStatus.COMPLETED
    assert warning.provider == "openai"
    assert warning.metadata["model"] == "test-model"
    assert warning.metadata["latency_seconds"] == 12.5
    assert warning.metadata["retry_count"] == 1
    assert warning.metadata["token_usage"]["total_tokens"] == 21


def test_llm_answer_filters_internal_caveats_from_final_answer_and_claims() -> None:
    evidence = _evidence()
    result = LLMAnswerGenerator(InternalCaveatLLMClient()).generate_answer(
        _context(
            [evidence],
            plan_metadata={
                "answer_mode": "limited",
                "limited_reason": (
                    "the available evidence did not support a validated complete answer"
                ),
                "limited_stop_reason": "quality_check_failed",
            },
        )
    )

    assert result.status == AgentStatus.LIMITED
    assert "Limited mode" not in result.final_answer
    assert "quality checks failed" not in result.final_answer
    assert "Evidence is narrow and company-specific." in result.final_answer
    caveat_claims = [
        claim.claim_text
        for claim in result.claims
        if claim.claim_type.value == "caveat"
    ]
    assert caveat_claims == ["Evidence is narrow and company-specific."]


@pytest.mark.parametrize(
    ("scenario", "warning_code"),
    [
        ("malformed_json", "llm_output_invalid"),
        ("partial_json", "llm_output_invalid"),
        ("missing_required_fields", "llm_output_invalid"),
        ("hallucinated_evidence_id", "llm_output_invalid"),
        ("provider_error_json", "llm_provider_error"),
        ("provider_exception", "llm_provider_error"),
        ("template_phrase_leak", "llm_template_phrase_leak"),
        ("unsafe_recommendation", "unsafe_investment_advice"),
    ],
)
def test_fake_llm_failure_scenarios_return_limited_answers(
    scenario: str,
    warning_code: str,
) -> None:
    result = LLMAnswerGenerator(FakeLLMClient(scenario)).generate_answer(
        _context([_evidence()])
    )

    assert result.status == AgentStatus.LIMITED
    assert warning_code in {warning.code for warning in result.warnings}


class LatencyWarningLLMClient:
    def generate_json(self, request: LLMRequest) -> LLMResponse:
        evidence_id = request.evidence_ids[0]
        return LLMResponse(
            content=json.dumps(
                {
                    "answer_markdown": (
                        f"Nvidia evidence supports a recent news update. [{evidence_id}]\n\n"
                        f"Storyline: the cited update links supply and demand. [{evidence_id}]\n\n"
                        "Potential impact: those factors could affect the outlook, but the "
                        f"analysis is uncertain. [{evidence_id}]"
                    ),
                    "supported_claims": [
                        {
                            "claim_text": (
                                "Nvidia evidence supports a recent news update."
                            ),
                            "evidence_ids": [evidence_id],
                        },
                        {
                            "claim_text": (
                                "Storyline: the cited update links supply and demand."
                            ),
                            "evidence_ids": [evidence_id],
                        },
                        {
                            "claim_text": (
                                "Potential impact: those factors could affect the outlook, "
                                "but the analysis is uncertain."
                            ),
                            "evidence_ids": [evidence_id],
                        }
                    ],
                    "caveats": [
                        (
                            "This is evidence-based scenario context, not a "
                            "buy/sell/hold recommendation."
                        )
                    ],
                }
            ),
            provider="openai",
            model="test-model",
            token_usage=TokenUsage(
                prompt_tokens=13,
                completion_tokens=8,
                total_tokens=21,
            ),
            metadata={
                "latency_seconds": 12.5,
                "latency_target_seconds": 10,
                "latency_target_exceeded": True,
                "retry_count": 1,
            },
        )


class InternalCaveatLLMClient:
    def generate_json(self, request: LLMRequest) -> LLMResponse:
        evidence_id = request.evidence_ids[0]
        return LLMResponse(
            content=json.dumps(
                {
                    "answer_markdown": (
                        "The supplied evidence supports only a cautious limited read "
                        f"on the recent news. [{evidence_id}]"
                    ),
                    "supported_claims": [
                        {
                            "claim_text": (
                                "The supplied evidence supports only a cautious limited read "
                                "on the recent news."
                            ),
                            "evidence_ids": [evidence_id],
                        }
                    ],
                    "caveats": [
                        "Limited mode: quality checks failed.",
                        "Evidence is narrow and company-specific.",
                    ],
                }
            ),
            provider="openai",
            model="test-model",
        )


def _context(
    evidence: list[EvidenceItem],
    *,
    question: str = "What happened to Nvidia?",
    entity_name: str = "Nvidia",
    tickers: list[str] | None = None,
    plan_metadata: dict[str, object] | None = None,
) -> AnswerGenerationContext:
    return AnswerGenerationContext(
        run_id="run-1",
        question=question,
        evidence=evidence,
        entity_name=entity_name,
        tickers=tickers if tickers is not None else ["NVDA"],
        minimum_evidence_count=1,
        warnings=[],
        plan_metadata=plan_metadata or {},
    )


def _evidence() -> EvidenceItem:
    excerpt = (
        "Nvidia described supply availability for a new accelerator. "
        "Nvidia also said cloud demand, software adoption, and export-control uncertainty "
        "were important context for the recent news window. "
        "The fixture evidence gives enough detail for the LLM prompt to satisfy the "
        "minimum viable evidence text threshold without depending on live provider data. "
        "Nvidia remains the named entity in this deterministic source record."
    )
    source = SourceItem(
        source_id="news-1",
        provider="fixture",
        title="Nvidia supply update",
        published_at=datetime(2026, 5, 18, tzinfo=UTC),
        retrieved_at=datetime(2026, 5, 21, tzinfo=UTC),
        excerpt=excerpt,
        raw_payload={"id": "news-1"},
    )
    return EvidenceItem.from_source(
        source,
        run_id="run-1",
        evidence_id="ev_001_news-1",
    )
