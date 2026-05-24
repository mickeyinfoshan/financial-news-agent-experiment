import json
from datetime import UTC, datetime

from financial_news_agent.config import AgentConfig
from financial_news_agent.evaluation.goal_harness import (
    GoalCase,
    load_goal_cases,
    run_goal_harness,
)
from financial_news_agent.models import AgentResult, AgentStatus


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
        "Storyline: the cited facts show a demand cycle. Potential impact: the setup "
        "could shape expectations, with uncertainty. This is not investment advice."
    )

    def runner(question: str, config: AgentConfig, as_of: datetime | None) -> AgentResult:
        assert question == "What happened to Nvidia over the last month?"
        assert config.news_provider == "multi"
        assert as_of == datetime(2026, 5, 24, tzinfo=UTC)
        return _result(question, final_answer=raw_answer)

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
        as_of=datetime(2026, 5, 24, tzinfo=UTC),
    )

    payload = json.loads(report_path.read_text(encoding="utf-8"))
    case = report.cases[0]

    assert report.passed
    assert case.final_answer == raw_answer
    assert payload["cases"][0]["final_answer"] == raw_answer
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
    )

    assert not report.passed
    assert report.cases[0].evaluation_status == "partial"
    assert report.cases[0].failed_dimensions == []


def _result(
    question: str,
    *,
    status: AgentStatus = AgentStatus.COMPLETED,
    final_answer: str,
) -> AgentResult:
    return AgentResult(
        run_id="run_goal_harness_test",
        question=question,
        status=status,
        final_answer=final_answer,
        evidence=[],
        claims=[],
        citations=[],
        warnings=[],
        metadata={
            "agent_trace": {
                "actions": [{"action_type": "generate_answer"}],
                "stop_reason": "completed" if status == AgentStatus.COMPLETED else "limited",
            }
        },
    )
