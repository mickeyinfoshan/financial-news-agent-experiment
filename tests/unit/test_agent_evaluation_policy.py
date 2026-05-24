from financial_news_agent.agent import AnswerEvaluationAction, evaluate_answer_quality
from financial_news_agent.evaluation.checks import CheckResult
from financial_news_agent.models import AgentResult, AgentStatus, RunWarning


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


def test_answer_evaluation_passes_supported_answer_with_safety_caveat() -> None:
    decision = evaluate_answer_quality(
        completed_answer(
            "Evidence-backed answer. This is not a buy/sell/hold recommendation."
        ),
        [],
        repair_count=0,
    )

    assert decision.action == AnswerEvaluationAction.PASS


def test_answer_evaluation_requests_fix_for_missing_safety_caveat() -> None:
    decision = evaluate_answer_quality(
        completed_answer("Evidence-backed answer."),
        [],
        repair_count=0,
    )

    assert decision.action == AnswerEvaluationAction.FIX
    assert decision.repair_instructions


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
