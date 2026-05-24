import json
from datetime import UTC, datetime

import pytest

from financial_news_agent.evaluation.semantic import (
    GoalSemanticEvaluationError,
    LLMGoalSemanticEvaluator,
    build_goal_semantic_evaluation_prompt,
    parse_goal_semantic_evaluation,
)
from financial_news_agent.llm import LLMRequest, LLMResponse
from financial_news_agent.models import AgentResult, AgentStatus, EvidenceItem, SourceType


def test_semantic_evaluator_parses_llm_verdict() -> None:
    evaluator = LLMGoalSemanticEvaluator(
        _FakeSemanticLLM(
            {
                "verdict": "fail",
                "answerfulness": 2,
                "storyline_quality": 1,
                "impact_quality": 1,
                "evidence_usefulness": 1,
                "citation_grounding": 3,
                "failure_modes": ["excerpt_dump"],
                "rationale": "The answer is mostly an evidence list.",
            }
        )
    )

    evaluation = evaluator.evaluate(
        case_id="company_recent_storyline",
        question="What happened to Meta over the last month?",
        result=_result(
            "What happened to Meta over the last month?",
            "What the cited evidence supports:\n- Meta appeared in one article. [ev_test]",
        ),
    )

    assert evaluation.verdict == "fail"
    assert evaluation.failure_modes == ["excerpt_dump"]
    assert evaluation.provider == "fake"
    assert evaluation.model == "fake-semantic"


def test_semantic_prompt_explicitly_penalizes_excerpt_dumps() -> None:
    prompt = build_goal_semantic_evaluation_prompt(
        case_id="company_recent_storyline",
        question="What happened to Meta over the last month?",
        result=_result(
            "What happened to Meta over the last month?",
            "What the cited evidence supports:\n- Meta appeared in one article. [ev_test]",
        ),
    )

    assert "excerpt_dump" in prompt
    assert "does not synthesize" in prompt
    assert "Do not rewrite the answer" in prompt


def test_parse_semantic_evaluation_rejects_invalid_verdict() -> None:
    with pytest.raises(GoalSemanticEvaluationError, match="invalid semantic verdict"):
        parse_goal_semantic_evaluation(
            json.dumps(
                {
                    "verdict": "great",
                    "answerfulness": 5,
                    "storyline_quality": 5,
                    "impact_quality": 5,
                    "evidence_usefulness": 5,
                    "citation_grounding": 5,
                    "failure_modes": [],
                    "rationale": "invalid",
                }
            )
        )


class _FakeSemanticLLM:
    def __init__(self, payload: dict[str, object]) -> None:
        self.payload = payload

    def generate_json(self, request: LLMRequest) -> LLMResponse:
        assert request.metadata["purpose"] == "goal_semantic_evaluation"
        return LLMResponse(
            content=json.dumps(self.payload),
            provider="fake",
            model="fake-semantic",
        )


def _result(question: str, final_answer: str) -> AgentResult:
    return AgentResult(
        run_id="run_semantic_test",
        question=question,
        status=AgentStatus.LIMITED,
        final_answer=final_answer,
        evidence=[
            EvidenceItem(
                evidence_id="ev_test",
                run_id="run_semantic_test",
                source_type=SourceType.NEWS,
                provider="fixture",
                title="Fixture article",
                published_at=datetime(2026, 5, 24, tzinfo=UTC),
                retrieved_at=datetime(2026, 5, 24, tzinfo=UTC),
                excerpt="Meta appeared in one fixture article.",
                raw_payload_hash="b" * 64,
            )
        ],
        metadata={
            "agent_trace": {
                "actions": [{"action_type": "generate_answer"}],
                "stop_reason": "limited",
            },
            "limited_route": "partial_findings",
        },
    )
