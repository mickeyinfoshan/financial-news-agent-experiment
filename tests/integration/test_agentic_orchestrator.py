import asyncio
from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.adapters.news import (
    FixtureNewsAdapter,
    NewsProviderCapabilities,
    NewsSearchRequest,
    NewsSearchResult,
)
from financial_news_agent.agent import (
    AgentActionType,
    AgentOrchestrator,
    ResearchState,
    StopReason,
)
from financial_news_agent.agent.models import AgentAction, AgentTrace
from financial_news_agent.agent.orchestrator import _news_search_route, choose_next_action
from financial_news_agent.answering import (
    AnswerGenerationContext,
    LLMAnswerGenerator,
    TemplateAnswerGenerator,
)
from financial_news_agent.answering.template import build_limited_answer
from financial_news_agent.config import AgentConfig
from financial_news_agent.llm import FakeLLMClient
from financial_news_agent.models import AgentStatus, RunWarning, SourceItem, SourceType
from financial_news_agent.pipeline import run_financial_news_answer
from financial_news_agent.planning import (
    LLMQuestionPlanner,
    QuestionPlan,
    TransitionalQuestionPlanner,
)

FIXTURE_PATH = Path(__file__).parents[1] / "fixtures" / "news" / "nvidia_recent.json"
AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def fixture_config() -> AgentConfig:
    return AgentConfig(answer_generator="template", news_fixture_path=FIXTURE_PATH)


def fixture_planner() -> TransitionalQuestionPlanner:
    return TransitionalQuestionPlanner()


def action(action_type: AgentActionType) -> AgentAction:
    return AgentAction(
        action_id=f"act_{action_type.value}",
        action_type=action_type,
        reason=f"{action_type.value} reason",
    )


def state_with_actions(
    actions: list[AgentActionType],
    *,
    plan: dict | None = None,
    evaluation_result: dict | None = None,
    stop_reason: StopReason | None = None,
) -> ResearchState:
    return ResearchState(
        run_id="run_test",
        question="What happened to Nvidia?",
        plan=plan,
        action_trace=AgentTrace(actions=[action(item) for item in actions]),
        evaluation_result=evaluation_result,
        stop_reason=stop_reason,
    )


def test_choose_next_action_starts_with_create_plan() -> None:
    assert choose_next_action(state_with_actions([])) == AgentActionType.CREATE_PLAN


def test_choose_next_action_generates_after_passed_evidence_evaluation() -> None:
    plan = {
        "needs_market_data": False,
        "requires_investment_advice_guard": False,
    }
    state = state_with_actions(
        [
            AgentActionType.CREATE_PLAN,
            AgentActionType.SEARCH_NEWS,
            AgentActionType.EVALUATE_EVIDENCE,
        ],
        plan=plan,
        evaluation_result={"evidence_action": "pass"},
    )

    assert choose_next_action(state) == AgentActionType.GENERATE_ANSWER


def test_choose_next_action_returns_limited_for_terminal_stop_reason() -> None:
    state = state_with_actions(
        [AgentActionType.CREATE_PLAN],
        stop_reason=StopReason.PLANNING_FAILED,
    )

    assert choose_next_action(state) == AgentActionType.RETURN_LIMITED


def test_public_runtime_executes_through_bounded_orchestrator() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        fixture_config(),
        planner=fixture_planner(),
        as_of=AS_OF,
    )

    trace = result.metadata["agent_trace"]

    assert result.status == AgentStatus.COMPLETED
    assert trace["stop_reason"] == StopReason.COMPLETED.value
    assert trace["actions"][0]["action_type"] == AgentActionType.CREATE_PLAN.value
    assert trace["actions"][-1]["action_type"] == AgentActionType.STOP_COMPLETED.value
    assert len(trace["actions"]) <= 16
    answer_evaluation = next(
        observation
        for observation in trace["observations"]
        if observation["summary"] == "Answer quality checks completed."
    )
    assert answer_evaluation["metadata"]["research_decision"]["action"] == "stop_completed"
    assert (
        answer_evaluation["metadata"]["research_decision"]["answer_mode"]
        == "completed"
    )


def test_max_step_fallback_returns_single_clean_limited_answer() -> None:
    result = asyncio.run(
        AgentOrchestrator(
            run_id="run-max-step",
            question="What happened to Nvidia over the last month?",
            config=fixture_config(),
            planner=fixture_planner(),
            news_adapter=FixtureNewsAdapter(FIXTURE_PATH),
            answer_generator=TemplateAnswerGenerator(),
            as_of=AS_OF,
            max_steps=1,
        ).run()
    )

    trace = result.metadata["agent_trace"]
    action_types = [action["action_type"] for action in trace["actions"]]

    assert result.status == AgentStatus.LIMITED
    assert trace["stop_reason"] == StopReason.MAX_STEPS_EXCEEDED.value
    assert action_types.count(AgentActionType.RETURN_LIMITED.value) == 1
    assert "max_steps_exceeded" not in result.final_answer
    assert "maximum step count" not in result.final_answer
    assert "available evidence was not enough" in result.final_answer


def test_orchestrator_filters_noisy_news_evidence_and_records_trace_metadata() -> None:
    result = run_financial_news_answer(
        "Why did Tesla fall today?",
        AgentConfig(answer_generator="template", market_data_provider="none"),
        news_adapter=NoisyTeslaAdapter(),
        planner=LLMQuestionPlanner(FakeLLMClient("planner_market_move_tesla")),
        as_of=AS_OF,
    )

    trace = result.metadata["agent_trace"]
    search_observation = next(
        observation
        for observation in trace["observations"]
        if observation["action_id"] == "act_002"
    )

    assert {item.title for item in result.evidence} == {
        "Tesla recall and India exit pressure valuation"
    }
    assert search_observation["metadata"]["relevance_kept_count"] == 1
    assert search_observation["metadata"]["relevance_dropped_count"] == 1
    assert search_observation["metadata"]["relevance_dropped_evidence_ids"] == [
        "ev_002_finnhub-TSLA-noisy"
    ]


def test_orchestrator_expands_renewable_industry_query_for_ticker_only_provider() -> None:
    adapter = RenewableTickerOnlyAdapter()

    result = run_financial_news_answer(
        "Why is the renewable energy sector under pressure?",
        AgentConfig(answer_generator="template", market_data_provider="none"),
        news_adapter=adapter,
        planner=LLMQuestionPlanner(FakeLLMClient("planner_industry_renewable")),
        as_of=AS_OF,
    )

    trace = result.metadata["agent_trace"]
    search_action = next(
        action
        for action in trace["actions"]
        if action["action_type"] == AgentActionType.SEARCH_NEWS.value
    )

    assert result.status == AgentStatus.COMPLETED
    assert adapter.requests[0].tickers[:3] == ["ENPH", "FSLR", "SEDG"]
    assert "solar" in adapter.requests[0].query
    assert "Enphase" not in adapter.requests[0].query
    assert "ENPH" not in adapter.requests[0].query
    assert search_action["metadata"]["industry_expansion"] == "renewable energy sector"
    assert search_action["metadata"]["industry_expansion_source"] == "question_plan"
    assert search_action["metadata"]["industry_expansion_tickers"][:3] == [
        "ENPH",
        "FSLR",
        "SEDG",
    ]
    assert search_action["metadata"]["industry_expansion_entities"][:2] == [
        "Enphase",
        "First Solar",
    ]
    assert "solar" in search_action["metadata"]["industry_expansion_terms"]
    assert "renewable energy sector's recent news storyline" in result.final_answer
    assert {item.provider for item in result.evidence} == {"finnhub"}


def test_orchestrator_uses_plan_supplied_baijiu_expansion_and_filters_noise() -> None:
    adapter = BaijiuTickerOnlyAdapter()

    result = run_financial_news_answer(
        "最近一个月白酒板块发生了什么？",
        AgentConfig(answer_generator="template", market_data_provider="none"),
        news_adapter=adapter,
        planner=LLMQuestionPlanner(FakeLLMClient("planner_industry_baijiu")),
        as_of=AS_OF,
    )

    trace = result.metadata["agent_trace"]
    search_action = next(
        action
        for action in trace["actions"]
        if action["action_type"] == AgentActionType.SEARCH_NEWS.value
    )
    search_observation = next(
        observation
        for observation in trace["observations"]
        if observation["action_id"] == search_action["action_id"]
    )

    assert result.status == AgentStatus.LIMITED
    assert adapter.requests[0].tickers[:2] == ["600519", "000858"]
    assert adapter.requests[0].query == "白酒板块"
    assert adapter.requests[1].query == "白酒"
    assert search_action["metadata"]["industry_expansion"] == "baijiu sector"
    assert search_action["metadata"]["industry_expansion_source"] == "question_plan"
    assert (
        search_action["metadata"]["industry_expansion_query_strategy"]
        == "local_language_focus"
    )
    assert search_action["metadata"]["industry_expansion_query_terms"][0] == "白酒板块"
    assert search_action["metadata"]["industry_expansion_tickers"][:2] == [
        "600519",
        "000858",
    ]
    assert "Kweichow Moutai" in search_action["metadata"]["industry_expansion_entities"]
    assert "white liquor" in search_action["metadata"]["industry_expansion_terms"]
    assert {item.title for item in result.evidence} == {
        "Kweichow Moutai baijiu inventory pressure"
    }
    assert search_observation["metadata"]["relevance_kept_count"] == 1
    assert search_observation["metadata"]["relevance_dropped_count"] == 1


def test_news_search_route_preserves_explicit_follow_up_for_cjk_plan() -> None:
    plan = QuestionPlan(
        entity_name="Hong Kong internet sector",
        tickers=[],
        search_query="Hong Kong internet sector recent financial news",
        days=30,
        minimum_evidence_count=3,
        needs_market_data=False,
        requires_investment_advice_guard=False,
        alternate_search_terms=[
            "港股互联网板块",
            "港股互联网",
            "互联网",
        ],
    )
    follow_up_query = (
        "Hong Kong internet stocks Tencent Alibaba Meituan earnings last month"
    )

    route = _news_search_route(plan, follow_up_query)

    assert route.query == follow_up_query
    assert route.metadata["industry_expansion_query_strategy"] == "provided_follow_up"


def test_orchestrator_uses_keyword_expansion_without_representative_tickers() -> None:
    adapter = GenericIndustryKeywordAdapter()

    result = run_financial_news_answer(
        "Why are regional banks under pressure?",
        AgentConfig(answer_generator="template", market_data_provider="none"),
        news_adapter=adapter,
        planner=LLMQuestionPlanner(FakeLLMClient("planner_industry_generic_no_tickers")),
        as_of=AS_OF,
    )

    trace = result.metadata["agent_trace"]
    search_action = next(
        action
        for action in trace["actions"]
        if action["action_type"] == AgentActionType.SEARCH_NEWS.value
    )

    assert result.status == AgentStatus.COMPLETED
    assert adapter.requests[0].tickers == []
    assert "commercial real estate" in adapter.requests[0].query
    assert search_action["metadata"]["industry_expansion_tickers"] == []
    assert "deposit costs" in search_action["metadata"]["industry_expansion_terms"]


def test_orchestrator_stops_llm_minimum_viable_loop_after_sufficient_evidence() -> None:
    result = run_financial_news_answer(
        "Why is the renewable energy sector under pressure?",
        AgentConfig(answer_generator="llm", market_data_provider="none"),
        news_adapter=RenewableTickerOnlyAdapter(),
        planner=StaticRenewableIndustryPlanner(),
        answer_generator=PromptMinimumViableFailureGenerator(),
        as_of=AS_OF,
    )

    trace = result.metadata["agent_trace"]
    action_types = [action["action_type"] for action in trace["actions"]]

    assert result.status == AgentStatus.LIMITED
    assert trace["stop_reason"] == StopReason.EVALUATION_LIMITED.value
    assert AgentActionType.SEARCH_MORE.value not in action_types
    assert result.metadata["limited_route"] == "llm_limited"
    assert not result.citations
    assert "Bottom line:" not in result.final_answer
    assert "Storyline and possible impact:" not in result.final_answer
    assert "llm_minimum_viable_evidence_missing" in {
        warning.code for warning in result.warnings
    }


def test_orchestrator_stops_llm_minimum_viable_loop_when_result_omits_evidence() -> None:
    result = run_financial_news_answer(
        "Why is the renewable energy sector under pressure?",
        AgentConfig(answer_generator="llm", market_data_provider="none"),
        news_adapter=RenewableTickerOnlyAdapter(),
        planner=StaticRenewableIndustryPlanner(),
        answer_generator=NoEvidenceMinimumViableFailureGenerator(),
        as_of=AS_OF,
    )

    trace = result.metadata["agent_trace"]
    action_types = [action["action_type"] for action in trace["actions"]]

    assert result.status == AgentStatus.LIMITED
    assert trace["stop_reason"] == StopReason.EVALUATION_LIMITED.value
    assert AgentActionType.SEARCH_MORE.value not in action_types
    assert result.metadata["limited_route"] == "llm_limited"
    assert not result.citations
    assert "renewable energy margin pressure" not in result.final_answer
    assert "llm_minimum_viable_evidence_missing" in {
        warning.code for warning in result.warnings
    }


def test_orchestrator_returns_cited_context_for_investment_guardrail() -> None:
    result = run_financial_news_answer(
        "Should I buy Nvidia now?",
        AgentConfig(answer_generator="template", news_fixture_path=FIXTURE_PATH),
        planner=LLMQuestionPlanner(FakeLLMClient("planner_investment_advice")),
        as_of=AS_OF,
    )

    trace = result.metadata["agent_trace"]

    assert result.status == AgentStatus.LIMITED
    assert result.metadata["limited_route"] == "safe_investment_context"
    assert result.citations
    assert trace["stop_reason"] == StopReason.INVESTMENT_ADVICE_GUARD.value
    assert "I cannot tell you whether to buy, sell, hold, short" in result.final_answer
    assert "Bottom line:" in result.final_answer
    assert "Storyline and possible impact:" in result.final_answer
    assert "you should buy" not in result.final_answer.lower()


def test_orchestrator_uses_llm_for_evidence_present_investment_guardrail() -> None:
    result = run_financial_news_answer(
        "Should I buy Nvidia now?",
        AgentConfig(answer_generator="llm", news_fixture_path=FIXTURE_PATH),
        answer_generator=LLMAnswerGenerator(FakeLLMClient("safe_investment_context")),
        planner=LLMQuestionPlanner(FakeLLMClient("planner_investment_advice")),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.LIMITED
    assert result.metadata["answer_generator"] == "llm"
    assert result.metadata["answer_mode"] == "limited"
    assert result.metadata["limited_route"] == "llm_limited"
    assert result.metadata["agent_trace"]["stop_reason"] == (
        StopReason.INVESTMENT_ADVICE_GUARD.value
    )
    assert "I cannot tell you whether to buy, sell, or hold Nvidia" in result.final_answer
    assert "Bottom line:" not in result.final_answer
    assert "Based on the cited evidence" not in result.final_answer
    assert result.citations


def test_orchestrator_falls_back_to_safe_context_when_limited_llm_safety_fails() -> None:
    result = run_financial_news_answer(
        "Should I buy Nvidia now?",
        AgentConfig(answer_generator="llm", news_fixture_path=FIXTURE_PATH),
        answer_generator=LLMAnswerGenerator(FakeLLMClient("unsafe_recommendation")),
        planner=LLMQuestionPlanner(FakeLLMClient("planner_investment_advice")),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.LIMITED
    assert result.metadata["limited_route"] == "safe_investment_context"
    assert result.citations
    assert "unsafe_investment_advice" in {warning.code for warning in result.warnings}
    assert "You should buy" not in result.final_answer
    assert "I cannot tell you whether to buy, sell, hold, short" in result.final_answer
    assert "Storyline and possible impact:" in result.final_answer


def test_orchestrator_uses_llm_for_no_evidence_limited_answer() -> None:
    result = run_financial_news_answer(
        "What is the hidden reason this obscure microcap will double?",
        AgentConfig(answer_generator="llm", news_fixture_path=FIXTURE_PATH),
        answer_generator=LLMAnswerGenerator(FakeLLMClient("no_evidence_limited")),
        planner=LLMQuestionPlanner(FakeLLMClient("planner_obscure_microcap")),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.LIMITED
    assert result.metadata["answer_generator"] == "llm"
    assert result.metadata["answer_mode"] == "limited"
    assert result.metadata["limited_route"] == "llm_limited"
    assert result.metadata["agent_trace"]["stop_reason"] == StopReason.INSUFFICIENT_EVIDENCE.value
    assert result.citations == []
    assert "no usable evidence was captured" in result.final_answer
    assert "What would help:" not in result.final_answer


def test_orchestrator_does_not_complete_when_answer_admits_unsupported_premise() -> None:
    result = run_financial_news_answer(
        "Why is the renewable energy sector under pressure?",
        AgentConfig(answer_generator="llm", market_data_provider="none"),
        news_adapter=RenewableTickerOnlyAdapter(),
        planner=LLMQuestionPlanner(FakeLLMClient("planner_industry_renewable")),
        answer_generator=LLMAnswerGenerator(FakeLLMClient("unsupported_premise_completed")),
        as_of=AS_OF,
    )

    trace = result.metadata["agent_trace"]
    action_types = [action["action_type"] for action in trace["actions"]]

    assert result.status == AgentStatus.LIMITED
    assert trace["stop_reason"] == StopReason.QUALITY_CHECK_FAILED.value
    assert AgentActionType.STOP_COMPLETED.value not in action_types
    assert AgentActionType.REPAIR_ANSWER.value in action_types
    assert result.metadata["limited_route"] == "llm_limited"
    assert "does not substantiate" in result.final_answer


def test_orchestrator_does_not_complete_when_answer_says_evidence_does_not_show_premise() -> None:
    result = run_financial_news_answer(
        "Why is the renewable energy sector under pressure?",
        AgentConfig(answer_generator="llm", market_data_provider="none"),
        news_adapter=RenewableTickerOnlyAdapter(),
        planner=LLMQuestionPlanner(FakeLLMClient("planner_industry_renewable")),
        answer_generator=LLMAnswerGenerator(
            FakeLLMClient("unsupported_premise_does_not_show_completed")
        ),
        as_of=AS_OF,
    )

    trace = result.metadata["agent_trace"]
    action_types = [action["action_type"] for action in trace["actions"]]

    assert result.status == AgentStatus.LIMITED
    assert trace["stop_reason"] in {
        StopReason.QUALITY_CHECK_FAILED.value,
        StopReason.EVALUATION_LIMITED.value,
    }
    assert AgentActionType.STOP_COMPLETED.value not in action_types
    answer_evaluation = next(
        observation
        for observation in trace["observations"]
        if observation["summary"] == "Answer quality checks completed."
    )
    assert "completed_answer_does_not_admit_scope_failure" in (
        answer_evaluation["metadata"]["failed_checks"]
    )
    assert "does not show" in result.final_answer


def test_orchestrator_blocks_completed_llm_long_window_with_weak_coverage() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(answer_generator="llm", market_data_provider="none"),
        news_adapter=ThinNvidiaAdapter(),
        planner=LLMQuestionPlanner(FakeLLMClient("planner_company_nvidia")),
        answer_generator=LLMAnswerGenerator(FakeLLMClient("success")),
        as_of=AS_OF,
    )

    trace = result.metadata["agent_trace"]
    action_types = [action["action_type"] for action in trace["actions"]]

    assert result.status == AgentStatus.LIMITED
    assert AgentActionType.STOP_COMPLETED.value not in action_types
    assert action_types.count(AgentActionType.SEARCH_MORE.value) == 2
    assert "evidence_window_too_narrow" in {warning.code for warning in result.warnings}


def test_orchestrator_blocks_completed_llm_long_window_with_narrow_coverage() -> None:
    result = run_financial_news_answer(
        "What happened to Nvidia over the last month?",
        AgentConfig(answer_generator="llm", market_data_provider="none"),
        news_adapter=NarrowWindowNvidiaAdapter(),
        planner=LLMQuestionPlanner(FakeLLMClient("planner_company_nvidia")),
        answer_generator=LLMAnswerGenerator(FakeLLMClient("success")),
        as_of=AS_OF,
    )

    trace = result.metadata["agent_trace"]
    action_types = [action["action_type"] for action in trace["actions"]]

    assert result.status == AgentStatus.LIMITED
    assert AgentActionType.STOP_COMPLETED.value not in action_types
    assert action_types.count(AgentActionType.SEARCH_MORE.value) == 2
    assert "evidence_window_too_narrow" in {warning.code for warning in result.warnings}
    assert any(
        "at least 18 needed" in warning.message
        for warning in result.warnings
        if warning.code == "evidence_window_too_narrow"
    )


def test_orchestrator_falls_back_to_cited_partial_when_llm_limited_output_invalid() -> None:
    result = run_financial_news_answer(
        "Why is the renewable energy sector under pressure?",
        AgentConfig(answer_generator="llm", market_data_provider="none"),
        news_adapter=RenewableTickerOnlyAdapter(),
        planner=LLMQuestionPlanner(FakeLLMClient("planner_industry_renewable")),
        answer_generator=LLMAnswerGenerator(FakeLLMClient("hallucinated_evidence_id")),
        as_of=AS_OF,
    )

    assert result.status == AgentStatus.LIMITED
    assert result.metadata["limited_route"] == "partial_findings"
    assert result.citations
    assert "LLM output could not be validated" not in result.final_answer
    assert "llm_output_invalid" in {warning.code for warning in result.warnings}


class NoisyTeslaAdapter:
    @property
    def capabilities(self) -> NewsProviderCapabilities:
        return NewsProviderCapabilities(
            provider="finnhub",
            supports_ticker_news=True,
            uses_query_text=False,
        )

    async def search(self, request: NewsSearchRequest) -> NewsSearchResult:
        return NewsSearchResult(
            items=[
                SourceItem(
                    source_id="finnhub-TSLA-relevant",
                    source_type=SourceType.NEWS,
                    provider="finnhub",
                    title="Tesla recall and India exit pressure valuation",
                    published_at=datetime(2026, 5, 20, tzinfo=UTC),
                    retrieved_at=AS_OF,
                    excerpt="Tesla news focused on a recall and manufacturing-plan changes.",
                    raw_payload={"id": "relevant"},
                    metadata={"symbols": ["TSLA"]},
                ),
                SourceItem(
                    source_id="finnhub-TSLA-noisy",
                    source_type=SourceType.NEWS,
                    provider="finnhub",
                    title="ELEKTROS gains momentum with lithium mining vision",
                    published_at=datetime(2026, 5, 20, tzinfo=UTC),
                    retrieved_at=AS_OF,
                    excerpt="A microcap company discussed hard-rock lithium exploration.",
                    raw_payload={"id": "noisy"},
                    metadata={"symbols": ["TSLA"]},
                ),
            ]
        )


class RenewableTickerOnlyAdapter:
    def __init__(self) -> None:
        self.requests: list[NewsSearchRequest] = []

    @property
    def capabilities(self) -> NewsProviderCapabilities:
        return NewsProviderCapabilities(
            provider="finnhub",
            supports_ticker_news=True,
            uses_query_text=False,
        )

    async def search(self, request: NewsSearchRequest) -> NewsSearchResult:
        self.requests.append(request)
        return NewsSearchResult(
            items=[
                SourceItem(
                    source_id="finnhub-ENPH-renewable",
                    source_type=SourceType.NEWS,
                    provider="finnhub",
                    title="Enphase renewable energy margin pressure",
                    published_at=datetime(2026, 5, 21, tzinfo=UTC),
                    retrieved_at=AS_OF,
                    excerpt=(
                        "Enphase said solar demand and clean energy margin pressure "
                        "remained important for renewable energy suppliers."
                    ),
                    raw_payload={"id": "enph"},
                    metadata={"symbols": ["ENPH"], "topics": ["solar demand"]},
                ),
                SourceItem(
                    source_id="finnhub-FSLR-renewable",
                    source_type=SourceType.NEWS,
                    provider="finnhub",
                    title="First Solar clean energy project timing weighs on outlook",
                    published_at=datetime(2026, 5, 19, tzinfo=UTC),
                    retrieved_at=AS_OF,
                    excerpt=(
                        "First Solar described renewable energy project timing, "
                        "utility demand, and clean energy policy uncertainty."
                    ),
                    raw_payload={"id": "fslr"},
                    metadata={"symbols": ["FSLR"], "topics": ["policy uncertainty"]},
                ),
                SourceItem(
                    source_id="finnhub-SEDG-renewable",
                    source_type=SourceType.NEWS,
                    provider="finnhub",
                    title="SolarEdge renewable energy inventory concerns continue",
                    published_at=datetime(2026, 5, 17, tzinfo=UTC),
                    retrieved_at=AS_OF,
                    excerpt=(
                        "SolarEdge commentary pointed to solar inventory concerns "
                        "and pressure across renewable energy equipment demand."
                    ),
                    raw_payload={"id": "sedg"},
                    metadata={"symbols": ["SEDG"], "topics": ["inventory concerns"]},
                ),
            ]
        )


class ThinNvidiaAdapter:
    @property
    def capabilities(self) -> NewsProviderCapabilities:
        return NewsProviderCapabilities(
            provider="finnhub",
            supports_ticker_news=True,
            uses_query_text=False,
        )

    async def search(self, request: NewsSearchRequest) -> NewsSearchResult:
        return NewsSearchResult(
            items=[
                SourceItem(
                    source_id=f"finnhub-NVDA-thin-{index}",
                    source_type=SourceType.NEWS,
                    provider="finnhub",
                    title=f"Nvidia thin coverage item {index}",
                    published_at=datetime(2026, 5, 20 - index, tzinfo=UTC),
                    retrieved_at=AS_OF,
                    excerpt=(
                        "Nvidia evidence says supplier commitments improved "
                        "accelerator availability for cloud customers."
                    ),
                    raw_payload={"id": f"thin-{index}"},
                    metadata={"symbols": ["NVDA"]},
                )
                for index in range(4)
            ]
        )


class NarrowWindowNvidiaAdapter:
    @property
    def capabilities(self) -> NewsProviderCapabilities:
        return NewsProviderCapabilities(
            provider="finnhub",
            supports_ticker_news=True,
            uses_query_text=False,
        )

    async def search(self, request: NewsSearchRequest) -> NewsSearchResult:
        return NewsSearchResult(
            items=[
                SourceItem(
                    source_id=f"finnhub-NVDA-narrow-{index}",
                    source_type=SourceType.NEWS,
                    provider="finnhub",
                    title=f"Nvidia narrow coverage item {index}",
                    published_at=datetime(2026, 5, 20 - index, tzinfo=UTC),
                    retrieved_at=AS_OF,
                    excerpt=(
                        "Nvidia evidence says AI infrastructure demand and earnings "
                        "expectations shaped the recent storyline."
                    ),
                    raw_payload={"id": f"narrow-{index}"},
                    metadata={"symbols": ["NVDA"]},
                )
                for index in range(6)
            ]
        )


class BaijiuTickerOnlyAdapter:
    def __init__(self) -> None:
        self.requests: list[NewsSearchRequest] = []

    @property
    def capabilities(self) -> NewsProviderCapabilities:
        return NewsProviderCapabilities(
            provider="finnhub",
            supports_ticker_news=True,
            uses_query_text=False,
        )

    async def search(self, request: NewsSearchRequest) -> NewsSearchResult:
        self.requests.append(request)
        return NewsSearchResult(
            items=[
                SourceItem(
                    source_id="finnhub-600519-baijiu",
                    source_type=SourceType.NEWS,
                    provider="finnhub",
                    title="Kweichow Moutai baijiu inventory pressure",
                    published_at=datetime(2026, 5, 19, tzinfo=UTC),
                    retrieved_at=AS_OF,
                    excerpt=(
                        "Kweichow Moutai baijiu channel inventory and wholesale "
                        "pricing pressure remained a focus for investors."
                    ),
                    raw_payload={"id": "baijiu"},
                    metadata={"symbols": ["600519"], "topics": ["baijiu inventory"]},
                ),
                SourceItem(
                    source_id="finnhub-600519-noisy",
                    source_type=SourceType.NEWS,
                    provider="finnhub",
                    title="Semiconductor AI infrastructure stocks gain",
                    published_at=datetime(2026, 5, 19, tzinfo=UTC),
                    retrieved_at=AS_OF,
                    excerpt="AI infrastructure stocks gained on chip demand.",
                    raw_payload={"id": "noisy"},
                    metadata={"symbols": ["600519"]},
                ),
            ]
        )


class GenericIndustryKeywordAdapter:
    def __init__(self) -> None:
        self.requests: list[NewsSearchRequest] = []

    @property
    def capabilities(self) -> NewsProviderCapabilities:
        return NewsProviderCapabilities(
            provider="keyword-news",
            supports_keyword_search=True,
            supports_industry_query=True,
            uses_query_text=True,
        )

    async def search(self, request: NewsSearchRequest) -> NewsSearchResult:
        self.requests.append(request)
        return NewsSearchResult(
            items=[
                SourceItem(
                    source_id="keyword-regional-banks-cre",
                    source_type=SourceType.NEWS,
                    provider="keyword-news",
                    title="Regional banks face commercial real estate pressure",
                    published_at=datetime(2026, 5, 20, tzinfo=UTC),
                    retrieved_at=AS_OF,
                    excerpt=(
                        "Regional banks described commercial real estate loan "
                        "pressure as a concern."
                    ),
                    raw_payload={"id": "cre"},
                    metadata={"topics": ["commercial real estate"]},
                ),
                SourceItem(
                    source_id="keyword-regional-banks-deposits",
                    source_type=SourceType.NEWS,
                    provider="keyword-news",
                    title="Deposit costs pressure regional bank margins",
                    published_at=datetime(2026, 5, 17, tzinfo=UTC),
                    retrieved_at=AS_OF,
                    excerpt=(
                        "Regional banks said deposit costs continued to weigh on "
                        "net interest margin."
                    ),
                    raw_payload={"id": "deposits"},
                    metadata={"topics": ["deposit costs"]},
                ),
                SourceItem(
                    source_id="keyword-regional-banks-credit",
                    source_type=SourceType.NEWS,
                    provider="keyword-news",
                    title="Credit quality concerns hit regional banks",
                    published_at=datetime(2026, 5, 14, tzinfo=UTC),
                    retrieved_at=AS_OF,
                    excerpt=(
                        "Regional banks reported investor concern about credit quality "
                        "and loan-loss reserves."
                    ),
                    raw_payload={"id": "credit"},
                    metadata={"topics": ["credit quality"]},
                ),
            ]
        )


class StaticRenewableIndustryPlanner:
    async def plan(self, question: str, *, as_of: datetime) -> QuestionPlan:
        return QuestionPlan(
            entity_name="renewable energy sector",
            tickers=[],
            search_query="renewable energy sector pressure financial news",
            days=30,
            minimum_evidence_count=3,
            needs_market_data=False,
            requires_investment_advice_guard=False,
            alternate_search_terms=[
                "renewable energy",
                "solar",
                "clean energy",
                "wind",
                "utility",
            ],
            representative_entities=[
                "Enphase",
                "First Solar",
                "SolarEdge",
                "NextEra",
            ],
            representative_tickers=["ENPH", "FSLR", "SEDG", "NEE", "BEPC"],
        )


class PromptMinimumViableFailureGenerator:
    def generate_answer(self, context: AnswerGenerationContext):
        return build_limited_answer(
            run_id=context.run_id,
            question=context.question,
            evidence=context.evidence,
            reason="LLM prompt did not include minimum viable evidence.",
            warnings=[
                *context.warnings,
                RunWarning(
                    code="llm_minimum_viable_evidence_missing",
                    message="LLM prompt did not include minimum viable evidence.",
                    retryable=False,
                ),
            ],
            metadata={
                "answer_generator": "llm",
                "limited_route": "llm_limited",
                "validation_failure_reason": "prompt minimum viable",
            },
        )


class NoEvidenceMinimumViableFailureGenerator:
    def generate_answer(self, context: AnswerGenerationContext):
        return build_limited_answer(
            run_id=context.run_id,
            question=context.question,
            evidence=[],
            reason="LLM prompt did not include minimum viable evidence.",
            warnings=[
                *context.warnings,
                RunWarning(
                    code="llm_minimum_viable_evidence_missing",
                    message="LLM prompt did not include minimum viable evidence.",
                    retryable=False,
                ),
            ],
            metadata={
                "answer_generator": "llm",
                "limited_route": "llm_limited",
                "validation_failure_reason": "prompt minimum viable",
            },
        )
