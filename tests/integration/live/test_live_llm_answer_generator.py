import os
from datetime import UTC, datetime
from pathlib import Path

import pytest

from financial_news_agent.config import AgentConfig
from financial_news_agent.models import AgentStatus
from financial_news_agent.pipeline import run_financial_news_answer

FIXTURE_PATH = Path(__file__).parents[2] / "fixtures" / "news" / "nvidia_recent.json"


@pytest.mark.skipif(
    not os.getenv("FINANCIAL_LLM_API_KEY"),
    reason="FINANCIAL_LLM_API_KEY is not set; skipping live LLM provider smoke test.",
)
def test_live_llm_answer_generator_returns_cited_non_template_answer() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(answer_generator="llm", news_fixture_path=FIXTURE_PATH),
        as_of=datetime(2026, 5, 21, tzinfo=UTC),
    )

    assert result.status in {AgentStatus.COMPLETED, AgentStatus.LIMITED}
    assert "Fixture-backed answer for:" not in result.final_answer
    assert "fixture evidence" not in result.final_answer.lower()
    assert result.citations
    if result.status == AgentStatus.LIMITED:
        assert result.metadata["limited_route"] == "partial_findings"
