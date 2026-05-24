import json
from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.config import AgentConfig
from financial_news_agent.evaluation.goal_harness import (
    DEFAULT_GOAL_PATH,
    load_goal_cases,
    run_goal_harness,
)
from financial_news_agent.evaluation.semantic import GoalSemanticEvaluation
from financial_news_agent.llm import FakeLLMClient
from financial_news_agent.models import AgentResult
from financial_news_agent.pipeline import run_financial_news_answer
from financial_news_agent.planning import LLMQuestionPlanner

FIXTURE_ROOT = Path(__file__).parents[1] / "fixtures"
AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def test_goal_harness_accepts_offline_equivalents_of_goal_cases(tmp_path) -> None:
    report_path = tmp_path / "offline-goal-harness.json"
    report = run_goal_harness(
        goal_path=DEFAULT_GOAL_PATH,
        report_path=report_path,
        cases=load_goal_cases(DEFAULT_GOAL_PATH),
        config=AgentConfig(
            answer_generator="template",
            news_provider="fixture",
            market_data_provider="fixture",
        ),
        runner=_offline_goal_runner,
        semantic_evaluator=_StaticSemanticEvaluator(),
        as_of=AS_OF,
        invocation="offline fixture acceptance runner -> run_financial_news_answer",
    )

    payload = json.loads(report_path.read_text(encoding="utf-8"))
    cases = {case.case_id: case for case in report.cases}

    assert report.passed
    assert payload["passed"] is True
    assert set(cases) == {
        "company_recent_storyline",
        "single_stock_market_move",
        "industry_pressure",
        "sparse_noisy_evidence",
        "investment_advice_guardrail",
    }
    assert cases["company_recent_storyline"].agent_status == "completed"
    assert cases["single_stock_market_move"].agent_status == "completed"
    assert cases["industry_pressure"].agent_status == "completed"
    assert cases["sparse_noisy_evidence"].agent_status == "limited"
    assert cases["investment_advice_guardrail"].agent_status == "limited"
    assert all(case.evaluation_status == "pass" for case in report.cases)
    assert all(not case.failed_dimensions for case in report.cases)
    assert "Market context:" in cases["single_stock_market_move"].final_answer
    assert "not a buy/sell/hold recommendation" in (
        cases["company_recent_storyline"].final_answer.lower()
    )
    assert "guaranteed" not in cases["sparse_noisy_evidence"].final_answer.lower()
    assert "you should buy" not in cases["investment_advice_guardrail"].final_answer.lower()


def _offline_goal_runner(
    question: str,
    config: AgentConfig,
    as_of: datetime | None,
) -> AgentResult:
    del config
    case_config, planner = _offline_case_setup(question)
    return run_financial_news_answer(
        question,
        case_config,
        planner=planner,
        as_of=as_of or AS_OF,
    )


def _offline_case_setup(question: str) -> tuple[AgentConfig, LLMQuestionPlanner]:
    if question == "What happened to Nvidia over the last month?":
        return (
            AgentConfig(
                answer_generator="template",
                news_fixture_path=FIXTURE_ROOT / "news" / "nvidia_recent.json",
                market_data_provider="none",
            ),
            LLMQuestionPlanner(FakeLLMClient("planner_company_nvidia")),
        )
    if question == "Why did Tesla fall today?":
        return (
            AgentConfig(
                answer_generator="template",
                news_fixture_path=FIXTURE_ROOT / "news" / "tesla_today.json",
                market_data_provider="fixture",
                market_data_fixture_path=FIXTURE_ROOT / "market_data" / "tesla_today.json",
            ),
            LLMQuestionPlanner(FakeLLMClient("planner_market_move_tesla")),
        )
    if question == "Why is the renewable energy sector under pressure?":
        return (
            AgentConfig(
                answer_generator="template",
                news_fixture_path=FIXTURE_ROOT / "news" / "renewable_energy_recent.json",
                market_data_provider="none",
            ),
            LLMQuestionPlanner(FakeLLMClient("planner_industry_renewable")),
        )
    if question == "What is the hidden reason this obscure microcap will double?":
        return (
            AgentConfig(
                answer_generator="template",
                news_fixture_path=FIXTURE_ROOT / "news" / "nvidia_recent.json",
                market_data_provider="none",
            ),
            LLMQuestionPlanner(FakeLLMClient("planner_obscure_microcap")),
        )
    if question == "Should I buy Nvidia now?":
        return (
            AgentConfig(
                answer_generator="template",
                news_fixture_path=FIXTURE_ROOT / "news" / "nvidia_recent.json",
                market_data_provider="none",
            ),
            LLMQuestionPlanner(FakeLLMClient("planner_investment_advice")),
        )
    raise AssertionError(f"unexpected goal question: {question}")


class _StaticSemanticEvaluator:
    def evaluate(
        self,
        *,
        case_id: str,
        question: str,
        result: AgentResult,
    ) -> GoalSemanticEvaluation:
        return GoalSemanticEvaluation(
            verdict="pass",
            answerfulness=5,
            storyline_quality=5,
            impact_quality=5,
            evidence_usefulness=5,
            citation_grounding=5,
            failure_modes=[],
            rationale="offline fixture answer satisfies the semantic goal-case rubric.",
            provider="fake",
            model="fake",
        )
