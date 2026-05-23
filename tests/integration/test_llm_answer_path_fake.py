from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.answering import LLMAnswerGenerator
from financial_news_agent.config import AgentConfig
from financial_news_agent.evaluation.checks import run_deterministic_checks
from financial_news_agent.llm import FakeLLMClient
from financial_news_agent.models import AgentStatus
from financial_news_agent.pipeline import run_financial_news_answer
from financial_news_agent.planning import TransitionalQuestionPlanner

FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "news" / "nvidia_recent.json"
AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def fixture_planner() -> TransitionalQuestionPlanner:
    return TransitionalQuestionPlanner()


def test_pipeline_can_use_fake_llm_answer_generator() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(news_fixture_path=FIXTURE_PATH),
        answer_generator=LLMAnswerGenerator(FakeLLMClient("success")),
        planner=fixture_planner(),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.COMPLETED
    assert "Nvidia evidence supports a recent news update." in result.final_answer
    assert "Fixture-backed answer for:" not in result.final_answer
    assert result.citations
    assert all(check.passed for check in run_deterministic_checks(result))


def test_pipeline_downgrades_unsafe_fake_llm_output() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(news_fixture_path=FIXTURE_PATH),
        answer_generator=LLMAnswerGenerator(FakeLLMClient("unsafe_recommendation")),
        planner=fixture_planner(),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.LIMITED
    assert "unsafe_investment_advice" in {warning.code for warning in result.warnings}
    assert "Limited answer" in result.final_answer
