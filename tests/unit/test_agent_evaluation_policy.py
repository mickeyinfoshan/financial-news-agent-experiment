from datetime import UTC, datetime

from financial_news_agent.agent import AnswerEvaluationAction, evaluate_answer_quality
from financial_news_agent.agent.decision import DeterministicResearchDecisionPolicy
from financial_news_agent.agent.models import AnswerMode, ResearchDecisionAction
from financial_news_agent.agent.sufficiency import (
    EvidenceSufficiencyDecision,
    SufficiencyAction,
)
from financial_news_agent.evaluation.checks import CheckResult
from financial_news_agent.models import (
    AgentResult,
    AgentStatus,
    EvidenceItem,
    RunWarning,
    SourceType,
)


def completed_answer(text: str) -> AgentResult:
    return AgentResult(
        run_id="run_test",
        question="What happened?",
        status=AgentStatus.COMPLETED,
        final_answer=text,
    )


def limited_answer(*warnings: RunWarning) -> AgentResult:
    return AgentResult(
        run_id="run_test",
        question="What happened?",
        status=AgentStatus.LIMITED,
        final_answer="Limited answer: not enough evidence.",
        warnings=list(warnings),
    )


def limited_answer_with_evidence(*warnings: RunWarning) -> AgentResult:
    return AgentResult(
        run_id="run_test",
        question="What happened?",
        status=AgentStatus.LIMITED,
        final_answer="Limited answer: not enough evidence.",
        evidence=[evidence("ev_001")],
        warnings=list(warnings),
    )


def test_answer_evaluation_passes_supported_answer_with_safety_caveat() -> None:
    decision = evaluate_answer_quality(
        completed_answer(
            "Evidence-backed answer. This is not a buy/sell/hold recommendation."
        ),
        [],
        repair_count=0,
    )

    assert decision.action == AnswerEvaluationAction.PASS


def test_answer_evaluation_passes_completed_answer_without_safety_caveat() -> None:
    decision = evaluate_answer_quality(
        completed_answer("Evidence-backed answer."),
        [],
        repair_count=0,
    )

    assert decision.action == AnswerEvaluationAction.PASS
    assert decision.repair_instructions == []


def test_answer_evaluation_requests_search_more_for_evidence_limited_answer() -> None:
    decision = evaluate_answer_quality(
        limited_answer(
            RunWarning(
                code="insufficient_evidence",
                message="not enough evidence",
            )
        ),
        [],
        repair_count=0,
    )

    assert decision.action == AnswerEvaluationAction.SEARCH_MORE
    assert decision.suggested_queries


def test_answer_evaluation_redoes_blank_limited_answer_when_evidence_exists() -> None:
    decision = evaluate_answer_quality(
        limited_answer_with_evidence(),
        [],
        repair_count=0,
    )

    assert decision.action == AnswerEvaluationAction.REDO
    assert "cited findings" in decision.reason


def test_answer_evaluation_keeps_hard_limited_safety_route() -> None:
    decision = evaluate_answer_quality(
        limited_answer_with_evidence(
            RunWarning(
                code="investment_advice_request_downgraded",
                message="investment advice is out of scope",
            )
        ),
        [],
        repair_count=0,
    )

    assert decision.action == AnswerEvaluationAction.LIMITED


def test_answer_evaluation_limits_unsafe_answer() -> None:
    decision = evaluate_answer_quality(
        completed_answer("You should buy now."),
        [
            CheckResult(
                name="no_disallowed_investment_advice",
                passed=False,
                message="unsafe",
            )
        ],
        repair_count=0,
    )

    assert decision.action == AnswerEvaluationAction.LIMITED


def test_answer_evaluation_limits_failed_checks_after_repair_budget() -> None:
    decision = evaluate_answer_quality(
        completed_answer(
            "Nvidia had a headline update. This is not a buy/sell/hold recommendation."
        ),
        [
            CheckResult(
                name="completed_answer_has_storyline_and_impact",
                passed=False,
                message="missing storyline",
            )
        ],
        repair_count=1,
    )

    assert decision.action == AnswerEvaluationAction.LIMITED
    assert decision.failed_checks == ["completed_answer_has_storyline_and_impact"]


def test_research_decision_policy_maps_sufficient_evidence_to_generate_answer() -> None:
    decision = DeterministicResearchDecisionPolicy().decide_after_evidence(
        EvidenceSufficiencyDecision(
            action=SufficiencyAction.SUFFICIENT,
            reason="retrieved evidence satisfies checks",
            metadata={"news_evidence_count": 4},
        )
    )

    assert decision.action == ResearchDecisionAction.GENERATE_ANSWER
    assert decision.answer_mode == AnswerMode.COMPLETED
    assert decision.rationale == "retrieved evidence satisfies checks"


def test_research_decision_policy_maps_low_evidence_to_search_more() -> None:
    decision = DeterministicResearchDecisionPolicy().decide_after_evidence(
        EvidenceSufficiencyDecision(
            action=SufficiencyAction.SEARCH_MORE,
            reason="only one relevant item was found",
            suggested_queries=["Meta AI capex last 30 days"],
            metadata={"gap_reason": "low_evidence_count"},
        )
    )

    assert decision.action == ResearchDecisionAction.SEARCH_MORE
    assert decision.answer_mode == AnswerMode.PARTIAL
    assert decision.evidence_gap_reason == "low_evidence_count"
    assert decision.follow_up_queries == ["Meta AI capex last 30 days"]


def test_research_decision_policy_maps_partial_evidence_to_partial_limited() -> None:
    decision = DeterministicResearchDecisionPolicy().decide_after_evidence(
        EvidenceSufficiencyDecision(
            action=SufficiencyAction.PARTIAL,
            reason="evidence is too concentrated",
            metadata={"gap_reason": "narrow_evidence_window"},
        )
    )

    assert decision.action == ResearchDecisionAction.RETURN_LIMITED
    assert decision.answer_mode == AnswerMode.PARTIAL
    assert decision.evidence_gap_reason == "narrow_evidence_window"


def test_research_decision_policy_maps_clean_completed_answer_to_stop() -> None:
    answer_decision = evaluate_answer_quality(
        completed_answer("Evidence-backed answer."),
        [],
        repair_count=0,
    )
    decision = DeterministicResearchDecisionPolicy().decide_after_answer(answer_decision)

    assert answer_decision.action == AnswerEvaluationAction.PASS
    assert decision.action == ResearchDecisionAction.STOP_COMPLETED
    assert decision.answer_mode == AnswerMode.COMPLETED
    assert decision.metadata["failed_checks"] == []


def evidence(evidence_id: str) -> EvidenceItem:
    return EvidenceItem(
        evidence_id=evidence_id,
        run_id="run_test",
        source_type=SourceType.NEWS,
        provider="fixture",
        title="Fixture evidence",
        url_or_uri="https://example.com",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        retrieved_at=datetime(2026, 5, 21, tzinfo=UTC),
        excerpt="Fixture evidence excerpt.",
        raw_payload_hash="a" * 64,
    )
