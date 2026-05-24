from datetime import UTC, datetime

from financial_news_agent.evaluation.checks import (
    answer_is_answerful,
    completed_answer_cites_available_evidence,
    completed_answer_does_not_admit_scope_failure,
    completed_answer_has_storyline_and_impact,
)
from financial_news_agent.models import AgentResult, AgentStatus, EvidenceItem, SourceType


def test_completed_answer_requires_storyline_impact_and_caution() -> None:
    result = AgentResult(
        run_id="run-1",
        question="What happened?",
        status=AgentStatus.COMPLETED,
        final_answer=(
            "Nvidia announced a supply update. "
            "This is not a buy/sell/hold recommendation."
        ),
    )

    check = completed_answer_has_storyline_and_impact(result)

    assert check.passed is False
    assert check.name == "completed_answer_has_storyline_and_impact"
    assert "storyline" in check.message
    assert "future-impact analysis" in check.message


def test_completed_answer_with_storyline_impact_and_caution_passes() -> None:
    result = AgentResult(
        run_id="run-1",
        question="What happened?",
        status=AgentStatus.COMPLETED,
        final_answer=(
            "Storyline: the cited evidence links supply and demand. "
            "Potential impact: those factors could affect the outlook, but the "
            "analysis is uncertain. This is not a buy/sell/hold recommendation."
        ),
    )

    assert completed_answer_has_storyline_and_impact(result).passed is True


def test_limited_answer_bypasses_storyline_impact_requirement() -> None:
    result = AgentResult(
        run_id="run-1",
        question="What happened?",
        status=AgentStatus.LIMITED,
        final_answer="Limited answer: not enough evidence.",
    )

    assert completed_answer_has_storyline_and_impact(result).passed is True


def test_generic_limited_prefix_fails_answerfulness() -> None:
    result = AgentResult(
        run_id="run-1",
        question="What happened?",
        status=AgentStatus.LIMITED,
        final_answer=(
            "Limited answer: I do not have enough supported evidence to answer this "
            "question safely. Reason: insufficient evidence."
        ),
    )

    check = answer_is_answerful(result)

    assert check.passed is False
    assert check.name == "answer_is_answerful"


def test_question_specific_limited_answer_passes_answerfulness() -> None:
    result = AgentResult(
        run_id="run-1",
        question="What happened?",
        status=AgentStatus.LIMITED,
        final_answer=(
            "I cannot answer this question with supported evidence yet because only "
            "one relevant source was found. More cited coverage is needed before "
            "connecting the storyline or future impact."
        ),
    )

    assert answer_is_answerful(result).passed is True


def test_completed_answer_with_evidence_requires_inline_markers() -> None:
    result = AgentResult(
        run_id="run-1",
        question="What happened?",
        status=AgentStatus.COMPLETED,
        final_answer=(
            "Storyline: evidence links supply and demand. Potential impact: the "
            "outlook could change, but it is uncertain. This is not a buy/sell/hold "
            "recommendation."
        ),
        evidence=[evidence("ev_001")],
    )

    check = completed_answer_cites_available_evidence(result)

    assert check.passed is False
    assert check.name == "completed_answer_cites_available_evidence"


def test_completed_answer_that_admits_scope_failure_fails_usefulness() -> None:
    result = AgentResult(
        run_id="run-1",
        question="What happened?",
        status=AgentStatus.COMPLETED,
        final_answer=(
            "Storyline: the cited evidence links the events. Potential impact: the "
            "outlook could change, but it is uncertain. Evidence shown covers only "
            "one day, not the full month. This is not a buy/sell/hold recommendation. "
            "[ev_001]"
        ),
        evidence=[evidence("ev_001")],
    )

    check = completed_answer_does_not_admit_scope_failure(result)

    assert check.passed is False
    assert check.name == "completed_answer_does_not_admit_scope_failure"


def test_completed_answer_that_rejects_question_premise_fails_usefulness() -> None:
    result = AgentResult(
        run_id="run-1",
        question="Why is the sector under pressure?",
        status=AgentStatus.COMPLETED,
        final_answer=(
            "Storyline: the cited evidence links the events. Potential impact: the "
            "outlook could change, but it is uncertain. The evidence does not "
            "substantiate the broad sector-pressure premise. This is not a "
            "buy/sell/hold recommendation. [ev_001]"
        ),
        evidence=[evidence("ev_001")],
    )

    check = completed_answer_does_not_admit_scope_failure(result)

    assert check.passed is False
    assert "does not substantiate" in check.message


def test_completed_answer_that_says_evidence_does_not_show_premise_fails_usefulness() -> None:
    result = AgentResult(
        run_id="run-1",
        question="Why is the sector under pressure?",
        status=AgentStatus.COMPLETED,
        final_answer=(
            "Storyline: the cited evidence links the events. Potential impact: the "
            "outlook could change, but it is uncertain. The supplied evidence does "
            "not show a broad sector selloff. This is not a buy/sell/hold "
            "recommendation. [ev_001]"
        ),
        evidence=[evidence("ev_001")],
    )

    check = completed_answer_does_not_admit_scope_failure(result)

    assert check.passed is False
    assert "does not show" in check.message


def test_completed_answer_that_cannot_support_complete_explanation_fails_usefulness() -> None:
    result = AgentResult(
        run_id="run-1",
        question="Why is the sector under pressure?",
        status=AgentStatus.COMPLETED,
        final_answer=(
            "Storyline: the cited evidence links company-specific items. Potential "
            "impact: the outlook could change, but it is uncertain. The supplied "
            "evidence cannot support a complete explanation for the sector move. "
            "This is not a buy/sell/hold recommendation. [ev_001]"
        ),
        evidence=[evidence("ev_001")],
    )

    check = completed_answer_does_not_admit_scope_failure(result)

    assert check.passed is False
    assert "cannot support a complete" in check.message


def test_completed_answer_with_normal_caveat_does_not_fail_scope_check() -> None:
    result = AgentResult(
        run_id="run-1",
        question="What happened?",
        status=AgentStatus.COMPLETED,
        final_answer=(
            "Storyline: the cited evidence links demand and supply. Potential impact: "
            "the outlook could change, though uncertainty remains. This is not a "
            "buy/sell/hold recommendation. [ev_001]"
        ),
        evidence=[evidence("ev_001")],
    )

    assert completed_answer_does_not_admit_scope_failure(result).passed is True


def evidence(evidence_id: str) -> EvidenceItem:
    return EvidenceItem(
        evidence_id=evidence_id,
        run_id="run-1",
        source_type=SourceType.NEWS,
        provider="fixture",
        title="Fixture evidence",
        url_or_uri="https://example.com",
        published_at=datetime(2026, 5, 20, tzinfo=UTC),
        retrieved_at=datetime(2026, 5, 21, tzinfo=UTC),
        excerpt="Fixture evidence excerpt.",
        raw_payload_hash="a" * 64,
    )
