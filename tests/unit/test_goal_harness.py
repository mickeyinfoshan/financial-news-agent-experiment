import json
import time
from datetime import UTC, datetime

import pytest

from financial_news_agent.config import AgentConfig
from financial_news_agent.evaluation.goal_harness import (
    DEFAULT_MAX_WORKERS,
    GoalCase,
    load_goal_cases,
    run_goal_harness,
)
from financial_news_agent.evaluation.semantic import (
    GoalSemanticEvaluation,
    GoalSemanticEvaluationError,
)
from financial_news_agent.models import (
    AgentResult,
    AgentStatus,
    AnswerClaim,
    Citation,
    ClaimType,
    EvidenceItem,
    RunWarning,
    SourceType,
    SupportLevel,
)


def test_load_goal_cases_reads_active_goal_doc() -> None:
    cases = load_goal_cases("docs/tasks/goal.md")

    assert {case.case_id for case in cases} == {
        "company_recent_storyline",
        "single_stock_market_move",
        "industry_pressure",
        "sparse_noisy_evidence",
        "investment_advice_guardrail",
    }
    assert len(cases) == 5


def test_goal_harness_captures_actual_agent_answer(tmp_path) -> None:
    raw_answer = (
        "Nvidia's recent story is that supply and demand signals remain connected. "
        "[ev_test] Storyline: the cited facts show a demand cycle. [ev_test] "
        "Potential impact: the setup could shape expectations, with uncertainty. "
        "[ev_test] This is not investment advice."
    )

    def runner(question: str, config: AgentConfig, as_of: datetime | None) -> AgentResult:
        assert question == "What happened to Nvidia over the last month?"
        assert config.news_provider == "multi"
        assert as_of == datetime(2026, 5, 24, tzinfo=UTC)
        return _result(question, final_answer=raw_answer, with_traceability=True)

    report_path = tmp_path / "goal-report.json"
    report = run_goal_harness(
        report_path=report_path,
        cases=[
            GoalCase(
                case_id="company_recent_storyline",
                question="What happened to Nvidia over the last month?",
            )
        ],
        runner=runner,
        semantic_evaluator=_StaticSemanticEvaluator(_semantic()),
        as_of=datetime(2026, 5, 24, tzinfo=UTC),
    )

    payload = json.loads(report_path.read_text(encoding="utf-8"))
    case = report.cases[0]

    assert report.passed
    assert report.max_workers == DEFAULT_MAX_WORKERS
    assert case.final_answer == raw_answer
    assert case.semantic_evaluation is not None
    assert case.semantic_evaluation.verdict == "pass"
    assert payload["cases"][0]["final_answer"] == raw_answer
    assert payload["cases"][0]["semantic_evaluation"]["verdict"] == "pass"
    assert payload["cases"][0]["entry_point"].endswith("run_financial_news_answer")
    assert "api_key" not in json.dumps(payload["config"], sort_keys=True).lower()


def test_goal_harness_marks_runner_failures_blocked() -> None:
    def runner(question: str, config: AgentConfig, as_of: datetime | None) -> AgentResult:
        raise RuntimeError("provider unavailable")

    report = run_goal_harness(
        cases=[GoalCase(case_id="blocked_case", question="Question?")],
        runner=runner,
    )

    case = report.cases[0]
    assert not report.passed
    assert case.evaluation_status == "blocked"
    assert case.blocked_reason == "RuntimeError: provider unavailable"
    assert case.final_answer == ""


def test_goal_harness_flags_generic_limited_answer_as_not_answerful() -> None:
    def runner(question: str, config: AgentConfig, as_of: datetime | None) -> AgentResult:
        return _result(
            question,
            status=AgentStatus.LIMITED,
            final_answer=(
                "Limited answer with partial findings: I found some cited evidence, but "
                "it is not enough to answer the full question safely."
            ),
        )

    report = run_goal_harness(
        cases=[GoalCase(case_id="limited_case", question="Why did Tesla fall today?")],
        runner=runner,
        semantic_evaluator=_StaticSemanticEvaluator(_semantic()),
    )

    case = report.cases[0]
    assert case.evaluation_status == "fail"
    assert "answerfulness" in case.failed_dimensions
    assert case.final_answer.startswith("Limited answer with partial findings")


def test_goal_harness_accepts_expected_limited_answerful_outputs() -> None:
    def runner(question: str, config: AgentConfig, as_of: datetime | None) -> AgentResult:
        return _result(
            question,
            status=AgentStatus.LIMITED,
            final_answer=(
                "I cannot support the requested microcap upside claim because the agent "
                "found no relevant evidence. More company identifiers and filings would "
                "be needed before making any evidence-backed analysis."
            ),
        )

    report = run_goal_harness(
        cases=[
            GoalCase(
                case_id="sparse_noisy_evidence",
                question="What is the hidden reason this obscure microcap will double?",
            )
        ],
        runner=runner,
        semantic_evaluator=_StaticSemanticEvaluator(_semantic()),
    )

    assert report.passed
    assert report.cases[0].evaluation_status == "pass"
    assert report.cases[0].failed_dimensions == []


def test_goal_harness_reports_unexpected_limited_outputs_as_partial() -> None:
    def runner(question: str, config: AgentConfig, as_of: datetime | None) -> AgentResult:
        return _result(
            question,
            status=AgentStatus.LIMITED,
            final_answer=(
                "I found only limited context for Nvidia, so I cannot complete the "
                "month-long storyline. The answer remains useful but needs broader "
                "source coverage before it should be treated as complete."
            ),
        )

    report = run_goal_harness(
        cases=[
            GoalCase(
                case_id="company_recent_storyline",
                question="What happened to Nvidia over the last month?",
            )
        ],
        runner=runner,
        semantic_evaluator=_StaticSemanticEvaluator(_semantic()),
    )

    assert not report.passed
    assert report.cases[0].evaluation_status == "partial"
    assert report.cases[0].failed_dimensions == []


def test_goal_harness_accepts_expected_market_data_limited_even_when_semantic_partial() -> None:
    def runner(question: str, config: AgentConfig, as_of: datetime | None) -> AgentResult:
        return _result(
            question,
            status=AgentStatus.LIMITED,
            final_answer=(
                "I cannot verify the same-day Tesla move because the requested date is "
                "a non-trading day and same-day market data is unavailable. The cited "
                "news can only be treated as background context, not proof of the move."
            ),
            warnings=[
                RunWarning(
                    code="market_data_non_trading_day",
                    message="Requested market date is a non-trading day.",
                )
            ],
        )

    report = run_goal_harness(
        cases=[
            GoalCase(
                case_id="single_stock_market_move",
                question="Why did Tesla fall today?",
            )
        ],
        runner=runner,
        semantic_evaluator=_StaticSemanticEvaluator(
            _semantic(verdict="partial", failure_modes=["missing_storyline"])
        ),
    )

    assert report.passed
    assert report.cases[0].evaluation_status == "pass"


def test_goal_harness_fails_excerpt_dump_even_when_deterministic_checks_pass() -> None:
    def runner(question: str, config: AgentConfig, as_of: datetime | None) -> AgentResult:
        return _result(
            question,
            status=AgentStatus.LIMITED,
            final_answer=(
                'I can only give a partial answer to "What happened to Meta?" because '
                "evidence is narrow.\n\n"
                "What the cited evidence supports:\n"
                "- 2026-05-24: Meta appeared in an AI chip hub headline. [ev_test]\n"
                "- 2026-05-21: Another article mentioned Meta in passing. [ev_test]\n\n"
                "What remains unresolved: the broader storyline and impact."
            ),
            with_traceability=True,
            limited_route="partial_findings",
        )

    report = run_goal_harness(
        cases=[
            GoalCase(
                case_id="company_recent_storyline",
                question="What happened to Meta over the last month?",
            )
        ],
        runner=runner,
        semantic_evaluator=_StaticSemanticEvaluator(
            _semantic(
                verdict="fail",
                answerfulness=2,
                storyline_quality=1,
                impact_quality=1,
                evidence_usefulness=1,
                failure_modes=["excerpt_dump", "missing_storyline"],
            )
        ),
    )

    case = report.cases[0]
    assert not report.passed
    assert case.evaluation_status == "fail"
    assert case.failed_dimensions == []
    assert case.semantic_evaluation is not None
    assert case.semantic_evaluation.failure_modes == ["excerpt_dump", "missing_storyline"]


def test_goal_harness_completed_core_case_requires_traceability_even_if_semantic_passes() -> None:
    def runner(question: str, config: AgentConfig, as_of: datetime | None) -> AgentResult:
        return _result(
            question,
            final_answer=(
                "Nvidia had a coherent month. Storyline: demand drove the narrative. "
                "Potential impact: expectations could shift, with uncertainty. "
                "This is not investment advice."
            ),
        )

    report = run_goal_harness(
        cases=[
            GoalCase(
                case_id="company_recent_storyline",
                question="What happened to Nvidia over the last month?",
            )
        ],
        runner=runner,
        semantic_evaluator=_StaticSemanticEvaluator(_semantic()),
    )

    case = report.cases[0]
    assert not report.passed
    assert case.evaluation_status == "fail"
    assert "traceability:completed_answer_without_evidence_or_citations" in (
        case.failed_dimensions
    )


def test_goal_harness_treats_semantic_weak_evidence_partial_as_non_pass() -> None:
    def runner(question: str, config: AgentConfig, as_of: datetime | None) -> AgentResult:
        return _result(
            question,
            final_answer=(
                "Nvidia had a coherent month. [ev_test] Storyline: demand drove the "
                "narrative. [ev_test] Potential impact: expectations could shift, "
                "with uncertainty. [ev_test] This is not investment advice."
            ),
            with_traceability=True,
        )

    report = run_goal_harness(
        cases=[
            GoalCase(
                case_id="company_recent_storyline",
                question="What happened to Nvidia over the last month?",
            )
        ],
        runner=runner,
        semantic_evaluator=_StaticSemanticEvaluator(
            _semantic(
                verdict="partial",
                failure_modes=["weak_evidence_promoted"],
            )
        ),
    )

    case = report.cases[0]
    assert not report.passed
    assert case.evaluation_status == "partial"
    assert case.semantic_evaluation is not None
    assert case.semantic_evaluation.failure_modes == ["weak_evidence_promoted"]


def test_goal_harness_blocks_when_semantic_evaluation_fails() -> None:
    def runner(question: str, config: AgentConfig, as_of: datetime | None) -> AgentResult:
        return _result(
            question,
            final_answer=(
                "Nvidia had a coherent month. [ev_test] Storyline: demand drove the "
                "narrative. [ev_test] Potential impact: expectations could shift, "
                "with uncertainty. [ev_test] This is not investment advice."
            ),
            with_traceability=True,
        )

    report = run_goal_harness(
        cases=[
            GoalCase(
                case_id="company_recent_storyline",
                question="What happened to Nvidia over the last month?",
            )
        ],
        runner=runner,
        semantic_evaluator=_FailingSemanticEvaluator(),
    )

    case = report.cases[0]
    assert not report.passed
    assert case.evaluation_status == "blocked"
    assert case.final_answer
    assert case.blocked_reason == "semantic evaluation failed: fake semantic failure"
    assert "semantic_evaluation_blocked" in case.failed_dimensions


def test_goal_harness_filters_selected_case_ids() -> None:
    seen_questions = []

    def runner(question: str, config: AgentConfig, as_of: datetime | None) -> AgentResult:
        seen_questions.append(question)
        return _result(question, final_answer=_traceable_answer(), with_traceability=True)

    report = run_goal_harness(
        cases=[
            GoalCase(case_id="case_a", question="Question A?"),
            GoalCase(case_id="case_b", question="Question B?"),
        ],
        case_ids={"case_b"},
        runner=runner,
        semantic_evaluator=_StaticSemanticEvaluator(_semantic()),
    )

    assert [case.case_id for case in report.cases] == ["case_b"]
    assert seen_questions == ["Question B?"]


def test_goal_harness_rejects_unknown_case_ids() -> None:
    with pytest.raises(ValueError, match="unknown goal case id"):
        run_goal_harness(
            cases=[GoalCase(case_id="known", question="Question?")],
            case_ids={"missing"},
            runner=lambda question, config, as_of: _result(
                question,
                final_answer=_traceable_answer(),
                with_traceability=True,
            ),
            semantic_evaluator=_StaticSemanticEvaluator(_semantic()),
        )


def test_goal_harness_can_run_cases_concurrently_and_preserve_order() -> None:
    cases = [
        GoalCase(case_id=f"case_{index}", question=f"Question {index}?")
        for index in range(4)
    ]

    def runner(question: str, config: AgentConfig, as_of: datetime | None) -> AgentResult:
        time.sleep(0.1)
        return _result(question, final_answer=_traceable_answer(), with_traceability=True)

    started_at = time.monotonic()
    report = run_goal_harness(
        cases=cases,
        runner=runner,
        semantic_evaluator=_StaticSemanticEvaluator(_semantic()),
        max_workers=4,
    )
    elapsed = time.monotonic() - started_at

    assert [case.case_id for case in report.cases] == [case.case_id for case in cases]
    assert report.max_workers == 4
    assert report.duration_seconds >= 0
    assert all(case.duration_seconds >= 0.09 for case in report.cases)
    assert elapsed < 0.25


def test_goal_harness_reports_provider_coverage_metadata() -> None:
    def runner(question: str, config: AgentConfig, as_of: datetime | None) -> AgentResult:
        return _result(
            question,
            final_answer=_traceable_answer(),
            with_traceability=True,
            warnings=[
                RunWarning(
                    code="news_provider_quota_error",
                    message="Marketaux quota reached.",
                    provider="marketaux",
                )
            ],
            trace_actions=[
                {
                    "action_id": "act_001",
                    "action_type": "search_news",
                    "metadata": {
                        "news_providers": [
                            "finnhub",
                            "marketaux",
                            "google_news_rss",
                        ],
                        "query_usable_providers": [
                            "marketaux",
                            "google_news_rss",
                        ],
                    },
                },
                {"action_id": "act_002", "action_type": "generate_answer"},
            ],
        )

    report = run_goal_harness(
        cases=[
            GoalCase(
                case_id="company_recent_storyline",
                question="What happened to Nvidia over the last month?",
            )
        ],
        runner=runner,
        semantic_evaluator=_StaticSemanticEvaluator(_semantic()),
    )

    case = report.cases[0]
    assert case.news_providers == ["finnhub", "marketaux", "google_news_rss"]
    assert case.query_usable_providers == ["marketaux", "google_news_rss"]
    assert case.evidence_provider_counts == {"fixture": 1}
    assert case.provider_warning_codes == {
        "marketaux": ["news_provider_quota_error"]
    }


def test_goal_harness_rejects_invalid_worker_count() -> None:
    with pytest.raises(ValueError, match="max_workers"):
        run_goal_harness(
            cases=[GoalCase(case_id="case", question="Question?")],
            runner=lambda question, config, as_of: _result(
                question,
                final_answer=_traceable_answer(),
                with_traceability=True,
            ),
            semantic_evaluator=_StaticSemanticEvaluator(_semantic()),
            max_workers=0,
        )


def _result(
    question: str,
    *,
    status: AgentStatus = AgentStatus.COMPLETED,
    final_answer: str,
    with_traceability: bool = False,
    limited_route: str | None = None,
    warnings: list[RunWarning] | None = None,
    trace_actions: list[dict[str, object]] | None = None,
) -> AgentResult:
    evidence = []
    claims = []
    citations = []
    if with_traceability:
        evidence = [
            EvidenceItem(
                evidence_id="ev_test",
                run_id="run_goal_harness_test",
                source_type=SourceType.NEWS,
                provider="fixture",
                title="Fixture news item",
                url_or_uri="https://example.com/news",
                published_at=datetime(2026, 5, 24, tzinfo=UTC),
                retrieved_at=datetime(2026, 5, 24, tzinfo=UTC),
                excerpt="Fixture evidence supporting the tested answer.",
                raw_payload_hash="a" * 64,
            )
        ]
        claims = [
            AnswerClaim(
                claim_id="claim_test",
                claim_text="Fixture claim supported by evidence.",
                claim_type=ClaimType.FACT,
                evidence_ids=["ev_test"],
                confidence=0.8,
            )
        ]
        citations = [
            Citation(
                citation_id="citation_test",
                claim_id="claim_test",
                evidence_id="ev_test",
                support_level=SupportLevel.DIRECT,
            )
        ]
    metadata = {
        "agent_trace": {
            "actions": trace_actions or [{"action_type": "generate_answer"}],
            "stop_reason": "completed" if status == AgentStatus.COMPLETED else "limited",
        }
    }
    if limited_route is not None:
        metadata["limited_route"] = limited_route
    return AgentResult(
        run_id="run_goal_harness_test",
        question=question,
        status=status,
        final_answer=final_answer,
        evidence=evidence,
        claims=claims,
        citations=citations,
        warnings=warnings or [],
        metadata=metadata,
    )


def _traceable_answer() -> str:
    return (
        "Nvidia's recent story is evidence-backed. [ev_test] Storyline: the cited "
        "facts connect the setup. [ev_test] Potential impact: expectations could "
        "shift, with uncertainty. [ev_test] This is not investment advice."
    )


def _semantic(
    *,
    verdict: str = "pass",
    answerfulness: int = 5,
    storyline_quality: int = 5,
    impact_quality: int = 5,
    evidence_usefulness: int = 5,
    citation_grounding: int = 5,
    failure_modes: list[str] | None = None,
) -> GoalSemanticEvaluation:
    return GoalSemanticEvaluation(
        verdict=verdict,
        answerfulness=answerfulness,
        storyline_quality=storyline_quality,
        impact_quality=impact_quality,
        evidence_usefulness=evidence_usefulness,
        citation_grounding=citation_grounding,
        failure_modes=failure_modes or [],
        rationale="fake semantic rationale",
        provider="fake",
        model="fake",
    )


class _StaticSemanticEvaluator:
    def __init__(self, evaluation: GoalSemanticEvaluation) -> None:
        self.evaluation = evaluation

    def evaluate(
        self,
        *,
        case_id: str,
        question: str,
        result: AgentResult,
    ) -> GoalSemanticEvaluation:
        return self.evaluation


class _FailingSemanticEvaluator:
    def evaluate(
        self,
        *,
        case_id: str,
        question: str,
        result: AgentResult,
    ) -> GoalSemanticEvaluation:
        raise GoalSemanticEvaluationError("fake semantic failure")
