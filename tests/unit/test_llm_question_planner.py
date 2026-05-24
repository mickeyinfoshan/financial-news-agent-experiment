import asyncio
from datetime import UTC, datetime

import pytest

from financial_news_agent.llm import FakeLLMClient
from financial_news_agent.planning import LLMQuestionPlanner, QuestionPlanningError

AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def plan_with_scenario(scenario: str, question: str):
    return asyncio.run(LLMQuestionPlanner(FakeLLMClient(scenario)).plan(question, as_of=AS_OF))


def test_llm_question_planner_accepts_company_plan() -> None:
    plan = plan_with_scenario(
        "planner_company_nvidia",
        "What happened to Nvidia over the last month?",
    )

    assert plan.entity_name == "Nvidia"
    assert plan.tickers == ["NVDA"]
    assert plan.search_query == "Nvidia recent financial news"
    assert plan.days == 30
    assert plan.minimum_evidence_count == 3
    assert plan.needs_market_data is False
    assert plan.requires_investment_advice_guard is False


def test_llm_question_planner_accepts_market_move_plan() -> None:
    plan = plan_with_scenario("planner_market_move_tesla", "Why did Tesla fall today?")

    assert plan.entity_name == "Tesla"
    assert plan.tickers == ["TSLA"]
    assert plan.days == 1
    assert plan.minimum_evidence_count == 1
    assert plan.needs_market_data is True


def test_llm_question_planner_downgrades_no_ticker_market_data_plan() -> None:
    plan = plan_with_scenario(
        "planner_market_move_no_ticker",
        "Why did the stock fall today?",
    )

    assert plan.tickers == []
    assert plan.needs_market_data is False
    assert [warning.code for warning in plan.planning_warnings] == [
        "planning_market_data_without_ticker_downgraded"
    ]


def test_llm_question_planner_accepts_industry_plan_without_ticker() -> None:
    plan = plan_with_scenario(
        "planner_industry_renewable",
        "Why is the renewable energy sector under pressure?",
    )

    assert plan.entity_name == "renewable energy sector"
    assert plan.tickers == []
    assert "renewable energy" in plan.search_query
    assert plan.needs_market_data is False
    assert plan.alternate_search_terms[:3] == [
        "renewable energy",
        "solar",
        "clean energy",
    ]
    assert plan.representative_entities[:2] == ["Enphase", "First Solar"]
    assert plan.representative_tickers[:3] == ["ENPH", "FSLR", "SEDG"]


def test_llm_question_planner_accepts_baijiu_industry_expansion() -> None:
    plan = plan_with_scenario(
        "planner_industry_baijiu",
        "最近一个月白酒板块发生了什么？",
    )

    assert plan.entity_name == "baijiu sector"
    assert plan.tickers == []
    assert "baijiu" in plan.search_query
    assert "白酒" in plan.alternate_search_terms
    assert "Kweichow Moutai" in plan.representative_entities
    assert plan.representative_tickers[:2] == ["600519", "000858"]


def test_llm_question_planner_preserves_original_language_terms() -> None:
    question = "最近一个月白酒板块发生了什么？"

    plan = plan_with_scenario("planner_industry_baijiu_english_only", question)

    assert plan.search_query == "baijiu sector recent financial news"
    assert question in plan.alternate_search_terms
    assert "白酒板块" in plan.alternate_search_terms
    assert "白酒" in plan.alternate_search_terms


def test_llm_question_planner_accepts_generic_industry_without_tickers() -> None:
    plan = plan_with_scenario(
        "planner_industry_generic_no_tickers",
        "Why are regional banks under pressure?",
    )

    assert plan.entity_name == "regional banks"
    assert plan.tickers == []
    assert plan.representative_tickers == []
    assert "commercial real estate" in plan.alternate_search_terms


def test_llm_question_planner_accepts_investment_advice_guard() -> None:
    plan = plan_with_scenario("planner_investment_advice", "Should I buy Nvidia now?")

    assert plan.requires_investment_advice_guard is True


@pytest.mark.parametrize(
    ("scenario", "expected_code"),
    [
        ("malformed_json", "planning_output_invalid"),
        ("missing_required_fields", "planning_output_invalid"),
        ("planner_bad_field_types", "planning_output_invalid"),
        ("provider_exception", "planning_provider_error"),
    ],
)
def test_llm_question_planner_rejects_invalid_output(
    scenario: str,
    expected_code: str,
) -> None:
    with pytest.raises(QuestionPlanningError) as error_info:
        plan_with_scenario(scenario, "What happened to Nvidia over the last month?")

    assert error_info.value.warning.code == expected_code


def test_llm_question_planner_rejects_blank_question() -> None:
    with pytest.raises(ValueError, match="question must not be blank"):
        plan_with_scenario("planner_company_nvidia", "   ")
