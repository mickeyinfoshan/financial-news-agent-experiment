from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.config import AgentConfig
from financial_news_agent.evaluation.checks import run_deterministic_checks
from financial_news_agent.models import AgentStatus, SourceType
from financial_news_agent.pipeline import run_financial_news_answer
from financial_news_agent.planning import TransitionalQuestionPlanner

NEWS_FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "news" / "nvidia_recent.json"
MARKET_FIXTURE_PATH = (
    Path(__file__).parents[1] / "fixtures" / "market_data" / "nvidia_recent.json"
)
AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def warning_codes(result) -> set[str]:
    return {warning.code for warning in result.warnings}


def fixture_planner() -> TransitionalQuestionPlanner:
    return TransitionalQuestionPlanner()


def test_market_context_is_added_as_citeable_evidence() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(
            answer_generator="template",
            news_fixture_path=NEWS_FIXTURE_PATH,
            market_data_provider="fixture",
            market_data_fixture_path=MARKET_FIXTURE_PATH,
        ),
        planner=fixture_planner(),
        as_of=AS_OF,
    )

    market_evidence = [
        item for item in result.evidence if item.source_type == SourceType.MARKET_DATA
    ]
    market_evidence_ids = {item.evidence_id for item in market_evidence}
    cited_evidence_ids = {citation.evidence_id for citation in result.citations}

    assert result.status == AgentStatus.COMPLETED
    assert market_evidence
    assert market_evidence_ids.issubset(cited_evidence_ids)
    assert "Market context:" in result.final_answer
    assert "average daily volume" in result.final_answer
    assert all(check.passed for check in run_deterministic_checks(result))


def test_missing_market_fixture_warns_and_keeps_news_answer_usable() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(
            answer_generator="template",
            news_fixture_path=NEWS_FIXTURE_PATH,
            market_data_provider="fixture",
            market_data_fixture_path=None,
        ),
        planner=fixture_planner(),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.COMPLETED
    assert "market_data_missing_fixture_path" in warning_codes(result)
    assert all(item.source_type == SourceType.NEWS for item in result.evidence)
    assert "Nvidia's recent news storyline" in result.final_answer
    assert all(check.passed for check in run_deterministic_checks(result))
