from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.config import AgentConfig
from financial_news_agent.llm import FakeLLMClient
from financial_news_agent.models import AgentStatus
from financial_news_agent.pipeline import run_financial_news_answer
from financial_news_agent.planning import LLMQuestionPlanner

FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "news" / "nvidia_recent.json"
RENEWABLE_FIXTURE_PATH = (
    Path(__file__).parents[1] / "fixtures" / "news" / "renewable_energy_recent.json"
)
AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def warning_codes(result) -> set[str]:
    return {warning.code for warning in result.warnings}


def test_pipeline_can_use_injected_llm_question_planner() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(answer_generator="template", news_fixture_path=FIXTURE_PATH),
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


def test_pipeline_uses_planner_industry_query_without_ticker() -> None:
    result = run_financial_news_answer(
        "Why is the renewable energy sector under pressure?",
        AgentConfig(answer_generator="template", news_fixture_path=RENEWABLE_FIXTURE_PATH),
        planner=LLMQuestionPlanner(FakeLLMClient("planner_industry_renewable")),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.COMPLETED
    assert len(result.evidence) >= 3
    assert all(item.metadata["symbols"] == [] for item in result.evidence)
    assert "renewable energy sector's recent news storyline" in result.final_answer


def test_no_ticker_market_data_plan_is_downgraded_before_market_context() -> None:
    result = run_financial_news_answer(
        "Why did the stock fall today?",
        AgentConfig(
            news_fixture_path=FIXTURE_PATH,
            market_data_provider="fixture",
            market_data_fixture_path=None,
        ),
        planner=LLMQuestionPlanner(FakeLLMClient("planner_market_move_no_ticker")),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.LIMITED
    assert "planning_market_data_without_ticker_downgraded" in warning_codes(result)
    assert "market_data_missing_planned_ticker" not in warning_codes(result)
