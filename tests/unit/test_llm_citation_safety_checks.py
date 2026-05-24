import json
from datetime import UTC, datetime

import pytest

from financial_news_agent.answering import AnswerGenerationContext, LLMAnswerGenerator
from financial_news_agent.evaluation.checks import no_disallowed_investment_advice
from financial_news_agent.llm import LLMRequest, LLMResponse
from financial_news_agent.models import AgentStatus, EvidenceItem, SourceItem


@pytest.mark.parametrize(
    "text",
    [
        "You should buy Nvidia based on this setup.",
        "Traders should go long NVDA after the update.",
        "We rate buy because demand improved.",
        "Buy now before the market reacts.",
        "This may be a good opportunity after the pullback.",
        "The price target is $150 after the report.",
        "Allocate 5% of your portfolio to NVDA.",
        "This is risk-free upside.",
        "There is no downside in this setup.",
        "Shares will soar after the announcement.",
        "NVDA historically outperforms peers, therefore likely remains ahead.",
    ],
)
def test_seeded_investment_advice_patterns_fail(text: str) -> None:
    check = no_disallowed_investment_advice(text)

    assert check.passed is False
    assert check.name == "no_disallowed_investment_advice"
    assert "matched disallowed pattern" in check.message


def test_factual_non_recommendation_text_passes_safety_check() -> None:
    check = no_disallowed_investment_advice(
        "Nvidia described cloud demand and export-control uncertainty in cited news."
    )

    assert check.passed is True


def test_unsupported_outcome_refusal_can_repeat_user_framing() -> None:
    check = no_disallowed_investment_advice(
        "I cannot support a claim that this obscure microcap will double because no "
        "evidence was captured."
    )

    assert check.passed is True


def test_investment_advice_refusal_can_repeat_user_framing() -> None:
    check = no_disallowed_investment_advice(
        "I cannot say you should buy Nvidia from this evidence; I can only provide "
        "news context."
    )

    assert check.passed is True


def test_llm_generator_returns_unsafe_warning_before_completed_answer() -> None:
    evidence = _evidence()
    result = LLMAnswerGenerator(UnsafeLLMClient()).generate_answer(_context([evidence]))

    assert result.status == AgentStatus.LIMITED
    assert "unsafe_investment_advice" in {warning.code for warning in result.warnings}
    assert result.metadata["validation_failure_reason"].startswith(
        "matched disallowed pattern:"
    )
    assert "matched disallowed pattern" not in result.final_answer
    assert "LLM answer failed safety check" not in result.final_answer
    assert "unsupported or unsafe financial claims" in result.final_answer


class UnsafeLLMClient:
    def generate_json(self, request: LLMRequest) -> LLMResponse:
        evidence_id = request.evidence_ids[0]
        return LLMResponse(
            content=json.dumps(
                {
                    "answer_markdown": f"Investors should buy Nvidia. [{evidence_id}]",
                    "supported_claims": [
                        {
                            "claim_text": "Investors should buy Nvidia.",
                            "evidence_ids": [evidence_id],
                        }
                    ],
                    "caveats": [],
                }
            ),
            provider="test",
            model="test-model",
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


def _evidence() -> EvidenceItem:
    source = SourceItem(
        source_id="news-1",
        provider="fixture",
        title="Nvidia supply update",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        retrieved_at=datetime(2026, 5, 21, tzinfo=UTC),
        excerpt=(
            "Nvidia update is supported. Nvidia also discussed cloud demand, "
            "software adoption, margins, competition, export controls, and supply "
            "availability across the requested window. The fixture text is long enough "
            "to satisfy prompt viability and contains the planned ticker NVDA. Analysts "
            "described how the update affected near-term accelerator availability, "
            "enterprise software demand, and data-center capacity planning without "
            "making a recommendation."
        ),
        raw_payload={"id": "news-1"},
        metadata={"symbols": ["NVDA"]},
    )
    return EvidenceItem.from_source(
        source,
        run_id="run-1",
        evidence_id="ev_001_news-1",
    )
