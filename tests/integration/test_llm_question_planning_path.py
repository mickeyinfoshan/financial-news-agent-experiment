from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.config import AgentConfig
from financial_news_agent.llm import FakeLLMClient
from financial_news_agent.models import AgentStatus
from financial_news_agent.pipeline import run_financial_news_answer
from financial_news_agent.planning import LLMQuestionPlanner

FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "news" / "nvidia_recent.json"
AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def warning_codes(result) -> set[str]:
    return {warning.code for warning in result.warnings}


def test_pipeline_can_use_injected_llm_question_planner() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(news_fixture_path=FIXTURE_PATH),
        planner=LLMQuestionPlanner(FakeLLMClient("planner_company_nvidia")),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.COMPLETED
    assert result.evidence
    assert result.citations


def test_default_llm_question_planner_fails_closed_without_credentials(monkeypatch) -> None:
    monkeypatch.delenv("FINANCIAL_LLM_API_KEY", raising=False)

    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(news_fixture_path=FIXTURE_PATH),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.LIMITED
    assert result.evidence == []
    assert "planning_failed" in warning_codes(result)
    assert "planning_missing_credentials" in warning_codes(result)
