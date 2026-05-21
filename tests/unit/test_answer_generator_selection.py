from datetime import UTC, datetime
from pathlib import Path

import pytest

from financial_news_agent.config import AgentConfig
from financial_news_agent.models import AgentStatus
from financial_news_agent.pipeline import run_financial_news_answer

FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "news" / "nvidia_recent.json"
AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def test_template_answer_generator_is_selected_by_config() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(answer_generator="template", news_fixture_path=FIXTURE_PATH),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.COMPLETED
    assert "Fixture-backed answer for:" in result.final_answer


def test_unsupported_answer_generator_fails_clearly() -> None:
    with pytest.raises(ValueError, match="unsupported answer_generator: llm"):
        run_financial_news_answer(
            "What happened to Nvidia over the last month?",
            AgentConfig(answer_generator="llm", news_fixture_path=FIXTURE_PATH),
            as_of=AS_OF,
        )
