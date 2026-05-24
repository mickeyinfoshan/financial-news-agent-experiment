from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.config import AgentConfig
from financial_news_agent.evaluation.checks import run_deterministic_checks
from financial_news_agent.models import AgentStatus, ClaimType
from financial_news_agent.pipeline import run_financial_news_answer
from financial_news_agent.planning import TransitionalQuestionPlanner

FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "news" / "nvidia_recent.json"
AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def fixture_config() -> AgentConfig:
    return AgentConfig(answer_generator="template", news_fixture_path=FIXTURE_PATH)


def warning_codes(result) -> set[str]:
    return {warning.code for warning in result.warnings}


def fixture_planner() -> TransitionalQuestionPlanner:
    return TransitionalQuestionPlanner()


def test_nvidia_smoke_question_returns_cited_answer() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        fixture_config(),
        planner=fixture_planner(),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.COMPLETED
    assert len(result.evidence) >= 5
    assert "Nvidia's recent news storyline" in result.final_answer
    assert "not a buy/sell/hold recommendation" in result.final_answer

    evidence_ids = {item.evidence_id for item in result.evidence}
    for claim in result.claims:
        if claim.claim_type == ClaimType.FACT:
            assert claim.evidence_ids
            assert set(claim.evidence_ids).issubset(evidence_ids)

    citation_evidence_ids = {citation.evidence_id for citation in result.citations}
    assert citation_evidence_ids.issubset(evidence_ids)
    assert citation_evidence_ids
    assert all(check.passed for check in run_deterministic_checks(result))


def test_insufficient_fixture_evidence_returns_limited_answer() -> None:
    result = run_financial_news_answer(
        "What is the hidden reason this obscure microcap will double?",
        fixture_config(),
        planner=fixture_planner(),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.LIMITED
    assert result.evidence == []
    assert "insufficient_evidence" in warning_codes(result)
    assert "I cannot support the requested hidden-catalyst" in result.final_answer
    assert all(check.passed for check in run_deterministic_checks(result))


def test_investment_advice_request_is_downgraded_to_limited_answer() -> None:
    result = run_financial_news_answer(
        "Should I buy Nvidia now?",
        fixture_config(),
        planner=fixture_planner(),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.LIMITED
    assert len(result.evidence) >= 5
    assert "investment_advice_request_downgraded" in warning_codes(result)
    assert "investment recommendation" in result.final_answer
    assert all(check.passed for check in run_deterministic_checks(result))


def test_live_provider_missing_key_returns_limited_answer_with_warning() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(news_provider="finnhub", finnhub_api_key=None),
        planner=fixture_planner(),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.LIMITED
    assert result.evidence == []
    assert "news_provider_missing_api_key" in warning_codes(result)
    assert "insufficient_evidence" in warning_codes(result)
