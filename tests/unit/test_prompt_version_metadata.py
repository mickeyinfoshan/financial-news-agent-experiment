import json
from datetime import UTC, datetime

from financial_news_agent.answering import (
    AnswerGenerationContext,
    LLMAnswerGenerator,
    PromptBuilderConfig,
)
from financial_news_agent.answering.prompts import prompt_template_hash
from financial_news_agent.llm import LLMRequest, LLMResponse, TokenUsage
from financial_news_agent.models import AgentStatus, EvidenceItem, SourceItem


def test_llm_request_and_result_include_prompt_and_provider_metadata() -> None:
    first = _evidence("ev_001_first", "first", datetime(2026, 5, 20, tzinfo=UTC))
    second = _evidence("ev_002_second", "second", datetime(2026, 5, 19, tzinfo=UTC))
    client = MetadataLLMClient()

    result = LLMAnswerGenerator(
        client,
        prompt_config=PromptBuilderConfig(
            max_excerpt_chars=500,
            max_evidence_chars=550,
        ),
    ).generate_answer(_context([first, second]))

    assert result.status == AgentStatus.COMPLETED
    assert client.requests[0].metadata["prompt_version"] == "llm_answer_v5"
    assert client.requests[0].metadata["prompt_template_hash"] == prompt_template_hash()
    assert client.requests[0].metadata["prompted_evidence_ids"] == [first.evidence_id]
    assert client.requests[0].metadata["omitted_evidence_ids"] == [second.evidence_id]
    assert result.metadata == {
        "answer_generator": "llm",
        "llm_provider": "test-provider",
        "llm_model": "test-model",
        "prompt_version": "llm_answer_v5",
        "prompt_template_hash": prompt_template_hash(),
        "prompted_evidence_ids": [first.evidence_id],
        "omitted_evidence_ids": [second.evidence_id],
        "minimum_viable_evidence": True,
        "minimum_viable_evidence_reason": None,
        "latency_ms": 123,
        "retry_count": 2,
        "token_usage": {
            "prompt_tokens": 11,
            "completion_tokens": 7,
            "total_tokens": 18,
        },
        "validation_failure_reason": None,
        "degraded_from_llm": False,
    }


def test_unknown_token_usage_is_persisted_as_null_fields() -> None:
    evidence = _evidence("ev_001_first", "first", datetime(2026, 5, 20, tzinfo=UTC))

    result = LLMAnswerGenerator(NoUsageLLMClient()).generate_answer(_context([evidence]))

    assert result.status == AgentStatus.COMPLETED
    assert result.metadata["token_usage"] == {
        "prompt_tokens": None,
        "completion_tokens": None,
        "total_tokens": None,
    }


class MetadataLLMClient:
    def __init__(self) -> None:
        self.requests: list[LLMRequest] = []

    def generate_json(self, request: LLMRequest) -> LLMResponse:
        self.requests.append(request)
        evidence_id = request.evidence_ids[0]
        return LLMResponse(
            content=_success_payload(evidence_id),
            provider="test-provider",
            model="test-model",
            token_usage=TokenUsage(
                prompt_tokens=11,
                completion_tokens=7,
                total_tokens=18,
            ),
            metadata={
                "latency_seconds": 0.1234,
                "retry_count": 2,
            },
        )


class NoUsageLLMClient:
    def generate_json(self, request: LLMRequest) -> LLMResponse:
        evidence_id = request.evidence_ids[0]
        return LLMResponse(
            content=_success_payload(evidence_id),
            provider="test-provider",
            model="test-model",
        )


def _success_payload(evidence_id: str) -> str:
    return json.dumps(
        {
            "answer_markdown": (
                f"Nvidia evidence supports a recent update. [{evidence_id}]\n\n"
                f"Storyline: the cited update links supply and demand. [{evidence_id}]\n\n"
                "Potential impact: those factors could affect the outlook, but the "
                f"analysis is uncertain. [{evidence_id}]"
            ),
            "supported_claims": [
                {
                    "claim_text": "Nvidia evidence supports a recent update.",
                    "evidence_ids": [evidence_id],
                },
                {
                    "claim_text": "Storyline: the cited update links supply and demand.",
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
                "This is evidence-based scenario context, not a buy/sell/hold recommendation."
            ],
        }
    )


def _context(evidence: list[EvidenceItem]) -> AnswerGenerationContext:
    return AnswerGenerationContext(
        run_id="run-1",
        question="What happened to Nvidia?",
        evidence=evidence,
        entity_name="Nvidia",
        tickers=["NVDA"],
        minimum_evidence_count=1,
        warnings=[],
        plan_metadata={
            "search_start_datetime": "2026-05-11T00:00:00+00:00",
            "search_end_datetime": "2026-05-21T00:00:00+00:00",
        },
    )


def _evidence(evidence_id: str, source_id: str, published_at: datetime) -> EvidenceItem:
    source = SourceItem(
        source_id=source_id,
        provider="fixture",
        title="Nvidia supply update",
        published_at=published_at,
        retrieved_at=datetime(2026, 5, 21, tzinfo=UTC),
        excerpt=(
            "Nvidia update is supported. Nvidia also discussed cloud demand, "
            "software adoption, margins, competition, export controls, and supply "
            "availability across the requested window. The fixture text is long enough "
            "to satisfy prompt viability and contains the planned ticker NVDA. Analysts "
            "described how the update affected near-term accelerator availability, "
            "enterprise software demand, and data-center capacity planning without "
            "making a recommendation. This extra detail keeps the prompt excerpt over "
            "the minimum viable threshold for metadata tests."
        ),
        raw_payload={"id": source_id},
        metadata={"symbols": ["NVDA"]},
    )
    return EvidenceItem.from_source(source, run_id="run-1", evidence_id=evidence_id)
