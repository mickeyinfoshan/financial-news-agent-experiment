from datetime import UTC, datetime
from pathlib import Path

import pytest

from financial_news_agent.config import AgentConfig
from financial_news_agent.models import AgentStatus
from financial_news_agent.pipeline import run_financial_news_answer
from financial_news_agent.planning import TransitionalQuestionPlanner

FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "news" / "nvidia_recent.json"
AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def fixture_planner() -> TransitionalQuestionPlanner:
    return TransitionalQuestionPlanner()


def test_llm_answer_generator_is_default(monkeypatch) -> None:
    monkeypatch.delenv("FINANCIAL_ANSWER_GENERATOR", raising=False)

    assert AgentConfig().answer_generator == "llm"


def test_template_answer_generator_is_selected_by_config() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(answer_generator="template", news_fixture_path=FIXTURE_PATH),
        planner=fixture_planner(),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.COMPLETED
    assert "Based on the cited evidence" in result.final_answer


def test_unsupported_answer_generator_fails_clearly() -> None:
    with pytest.raises(ValueError, match="unsupported answer_generator: unknown"):
        run_financial_news_answer(
            "What happened to Nvidia over the last month?",
            AgentConfig(answer_generator="unknown", news_fixture_path=FIXTURE_PATH),
            planner=fixture_planner(),
            as_of=AS_OF,
        )


def test_llm_answer_generator_missing_key_fails_closed(monkeypatch) -> None:
    monkeypatch.delenv("FINANCIAL_LLM_API_KEY", raising=False)

    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(
            answer_generator="llm",
            news_fixture_path=FIXTURE_PATH,
            llm_failure_threshold=99,
        ),
        planner=fixture_planner(),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.LIMITED
    assert "llm_provider_error" in {warning.code for warning in result.warnings}


def test_default_llm_answer_generator_missing_key_fails_closed(monkeypatch) -> None:
    monkeypatch.delenv("FINANCIAL_ANSWER_GENERATOR", raising=False)
    monkeypatch.delenv("FINANCIAL_LLM_API_KEY", raising=False)

    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(news_fixture_path=FIXTURE_PATH, llm_failure_threshold=99),
        planner=fixture_planner(),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.LIMITED
    assert AgentConfig().answer_generator == "llm"
    assert "llm_provider_error" in {warning.code for warning in result.warnings}
