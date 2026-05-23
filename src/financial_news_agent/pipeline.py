"""Proof-slice pipeline for fixture and live news paths."""

from __future__ import annotations

import asyncio
import hashlib
from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.adapters.market_data import (
    FixtureMarketDataClient,
    MarketDataClient,
    MarketDataRequest,
    MarketDataResult,
)
from financial_news_agent.adapters.news import (
    FinnhubNewsAdapter,
    FixtureNewsAdapter,
    NewsAdapter,
    NewsSearchRequest,
)
from financial_news_agent.agent import (
    AgentActionType,
    AgentTraceBuilder,
    StopReason,
    metadata_with_agent_trace,
)
from financial_news_agent.answering import (
    AnswerGenerationContext,
    AnswerGenerator,
    DegradingAnswerGenerator,
    LLMAnswerGenerator,
    PromptBuilderConfig,
    ProviderFailureState,
    TemplateAnswerGenerator,
    build_limited_answer,
)
from financial_news_agent.config import AgentConfig
from financial_news_agent.evaluation.checks import all_checks_passed, run_deterministic_checks
from financial_news_agent.evidence import normalize_sources_to_evidence
from financial_news_agent.llm import OpenAILLMClient
from financial_news_agent.models import AgentResult, RunWarning
from financial_news_agent.planning import (
    LLMQuestionPlanner,
    QuestionPlan,
    QuestionPlanner,
    QuestionPlanningError,
    plan_question_transitionally,
)

_LLM_PROVIDER_FAILURE_STATE = ProviderFailureState()


def run_financial_news_answer(
    question: str,
    config: AgentConfig | None = None,
    *,
    answer_generator: AnswerGenerator | None = None,
    news_adapter: NewsAdapter | None = None,
    market_data_client: MarketDataClient | None = None,
    planner: QuestionPlanner | None = None,
    as_of: datetime | None = None,
) -> AgentResult:
    """Run the fixture-backed proof slice from a synchronous caller."""

    return asyncio.run(
        run_financial_news_answer_async(
            question,
            config,
            answer_generator=answer_generator,
            news_adapter=news_adapter,
            market_data_client=market_data_client,
            planner=planner,
            as_of=as_of,
        )
    )


async def run_financial_news_answer_async(
    question: str,
    config: AgentConfig | None = None,
    *,
    answer_generator: AnswerGenerator | None = None,
    news_adapter: NewsAdapter | None = None,
    market_data_client: MarketDataClient | None = None,
    planner: QuestionPlanner | None = None,
    as_of: datetime | None = None,
) -> AgentResult:
    config = config or AgentConfig()
    as_of = _ensure_aware_datetime(as_of or datetime.now(UTC))
    run_id = _make_run_id(question, as_of)
    planner = planner or _planner_from_config(config)
    trace = AgentTraceBuilder()
    plan_action = trace.record_action(
        AgentActionType.CREATE_PLAN,
        "Create a research plan for the user question.",
        metadata={"as_of": as_of.isoformat()},
    )
    try:
        plan = await planner.plan(question, as_of=as_of)
    except QuestionPlanningError as error:
        trace.record_observation(
            plan_action,
            "Question planning failed before retrieval.",
            warnings=[error.warning],
            metadata={"error": str(error)},
        )
        trace.record_action(
            AgentActionType.RETURN_LIMITED,
            "Return limited answer because question planning failed.",
        )
        trace.set_stop_reason(StopReason.PLANNING_FAILED)
        return build_limited_answer(
            run_id=run_id,
            question=question,
            evidence=[],
            reason="question planning failed",
            warnings=[
                RunWarning(
                    code="planning_failed",
                    message="Question planning failed before retrieval.",
                    retryable=error.warning.retryable,
                ),
                error.warning,
            ],
            metadata=metadata_with_agent_trace(
                {"validation_failure_reason": str(error)},
                trace,
            ),
        )
    trace.record_observation(
        plan_action,
        "Question plan created.",
        warnings=plan.planning_warnings,
        metadata={
            "entity_name": plan.entity_name,
            "tickers": plan.tickers,
            "search_query": plan.search_query,
            "days": plan.days,
            "minimum_evidence_count": plan.minimum_evidence_count,
            "needs_market_data": plan.needs_market_data,
            "requires_investment_advice_guard": plan.requires_investment_advice_guard,
        },
    )
    answer_generator = answer_generator or _answer_generator_from_config(config)
    adapter = news_adapter or _adapter_from_config(config)

    search_request = NewsSearchRequest.recent_company_news(
        plan.search_query,
        tickers=plan.tickers,
        as_of=as_of,
        days=plan.days,
        limit=10,
    )
    search_action = trace.record_action(
        AgentActionType.SEARCH_NEWS,
        "Search recent financial news for the planned query.",
        metadata={
            "query": search_request.query,
            "tickers": search_request.tickers,
            "start_datetime": search_request.start_datetime.isoformat(),
            "end_datetime": search_request.end_datetime.isoformat(),
        },
    )
    news_result = await adapter.search(search_request)
    warnings = [*plan.planning_warnings, *news_result.warnings]
    news_evidence = normalize_sources_to_evidence(news_result.items, run_id=run_id)
    trace.record_observation(
        search_action,
        f"Retrieved {len(news_evidence)} news evidence item(s).",
        evidence=news_evidence,
        warnings=news_result.warnings,
        metadata={"news_item_count": len(news_result.items)},
    )

    market_action = None
    if plan.needs_market_data:
        market_action = trace.record_action(
            AgentActionType.FETCH_MARKET_DATA,
            "Fetch market data requested by the question plan.",
            metadata={"tickers": plan.tickers},
        )
    market_result = await _market_data_for_plan(
        plan,
        search_request=search_request,
        config=config,
        market_data_client=market_data_client,
    )
    warnings.extend(market_result.warnings)
    market_evidence = normalize_sources_to_evidence(market_result.items, run_id=run_id)
    if market_action is not None:
        trace.record_observation(
            market_action,
            f"Retrieved {len(market_evidence)} market-data evidence item(s).",
            evidence=market_evidence,
            warnings=market_result.warnings,
            metadata={"market_item_count": len(market_result.items)},
        )
    evidence = [*news_evidence, *market_evidence]

    if len(news_evidence) < plan.minimum_evidence_count:
        warnings.append(
            RunWarning(
                code="insufficient_evidence",
                message=(
                    f"Only {len(news_evidence)} relevant news evidence item(s) were found; "
                    f"{plan.minimum_evidence_count} are required."
                ),
                retryable=False,
                metadata={
                    "news_evidence_count": len(news_evidence),
                    "minimum_evidence_count": plan.minimum_evidence_count,
                },
            )
        )
        evaluation_action = trace.record_action(
            AgentActionType.EVALUATE_EVIDENCE,
            "Evaluate whether retrieved evidence is sufficient before answering.",
        )
        trace.record_observation(
            evaluation_action,
            "Evidence is insufficient for a completed answer.",
            evidence=evidence,
            warnings=warnings,
            metadata={
                "news_evidence_count": len(news_evidence),
                "minimum_evidence_count": plan.minimum_evidence_count,
            },
        )
        trace.record_action(
            AgentActionType.RETURN_LIMITED,
            "Return limited answer because evidence is insufficient.",
        )
        trace.set_stop_reason(StopReason.INSUFFICIENT_EVIDENCE)
        result = build_limited_answer(
            run_id=run_id,
            question=question,
            evidence=evidence,
            reason=(
                f"only {len(news_evidence)} relevant news evidence item(s) were found; "
                f"{plan.minimum_evidence_count} are required"
            ),
            warnings=warnings,
            metadata=metadata_with_agent_trace({}, trace),
        )
        return _apply_quality_gate(result)

    if plan.requires_investment_advice_guard:
        warnings.append(
            RunWarning(
                code="investment_advice_request_downgraded",
                message=(
                    "The question asks for investment advice; Stage 3 only supports cited "
                    "news summaries and cautious scenario context."
                ),
                retryable=False,
            )
        )
        trace.record_action(
            AgentActionType.RETURN_LIMITED,
            "Return limited answer because the question asks for investment advice.",
        )
        trace.set_stop_reason(StopReason.INVESTMENT_ADVICE_GUARD)
        result = build_limited_answer(
            run_id=run_id,
            question=question,
            evidence=evidence,
            reason=(
                "the question asks for investment advice; Stage 3 only supports cited "
                "news summaries and cautious scenario context"
            ),
            warnings=warnings,
            metadata=metadata_with_agent_trace({}, trace),
        )
        return _apply_quality_gate(result)

    generate_action = trace.record_action(
        AgentActionType.GENERATE_ANSWER,
        "Generate an evidence-cited answer from the retrieved evidence.",
        metadata={"evidence_count": len(evidence)},
    )
    result = answer_generator.generate_answer(
        AnswerGenerationContext(
            run_id=run_id,
            question=question,
            evidence=evidence,
            entity_name=plan.entity_name,
            tickers=plan.tickers,
            minimum_evidence_count=plan.minimum_evidence_count,
            warnings=warnings,
            plan_metadata={
                "requires_investment_advice_guard": plan.requires_investment_advice_guard,
                "search_start_datetime": search_request.start_datetime.isoformat(),
                "search_end_datetime": search_request.end_datetime.isoformat(),
            },
        )
    )
    trace.record_observation(
        generate_action,
        f"Generated answer with status {result.status.value}.",
        evidence=result.evidence,
        warnings=result.warnings,
        metadata={
            "claim_count": len(result.claims),
            "citation_count": len(result.citations),
        },
    )
    evaluate_action = trace.record_action(
        AgentActionType.EVALUATE_ANSWER,
        "Run deterministic answer quality checks.",
    )
    checks = run_deterministic_checks(result)
    failed_checks = [check.name for check in checks if not check.passed]
    trace.record_observation(
        evaluate_action,
        "Answer quality checks completed.",
        warnings=result.warnings,
        metadata={"failed_checks": failed_checks},
    )
    if failed_checks:
        trace.record_action(
            AgentActionType.RETURN_LIMITED,
            "Return limited answer because deterministic quality checks failed.",
            metadata={"failed_checks": failed_checks},
        )
        trace.set_stop_reason(StopReason.QUALITY_CHECK_FAILED)
    else:
        trace.record_action(
            AgentActionType.STOP_COMPLETED,
            "Stop with a completed cited answer.",
        )
        trace.set_stop_reason(StopReason.COMPLETED)
    result = _result_with_metadata(result, metadata_with_agent_trace(result.metadata, trace))
    return _apply_quality_gate(result)


def plan_question(question: str, *, as_of: datetime) -> QuestionPlan:
    """Compatibility wrapper for callers not yet migrated to QuestionPlanner."""

    return plan_question_transitionally(question, as_of=as_of)


def _adapter_from_config(config: AgentConfig) -> NewsAdapter:
    if config.news_provider != "fixture":
        if config.news_provider == "finnhub":
            return FinnhubNewsAdapter(
                api_key=config.finnhub_api_key,
                timeout_seconds=config.request_timeout_seconds,
            )
        raise ValueError(f"unsupported news_provider for Stage 3: {config.news_provider}")
    if config.news_fixture_path is None:
        raise ValueError("news_fixture_path is required when using the fixture news provider")
    return FixtureNewsAdapter(Path(config.news_fixture_path))


def _answer_generator_from_config(config: AgentConfig) -> AnswerGenerator:
    if config.answer_generator == "template":
        return TemplateAnswerGenerator()
    if config.answer_generator == "llm":
        llm_config = config.llm_config
        if llm_config.provider != "openai":
            raise ValueError(f"unsupported llm_provider: {llm_config.provider}")
        return DegradingAnswerGenerator(
            LLMAnswerGenerator(
                OpenAILLMClient(llm_config),
                prompt_config=PromptBuilderConfig(
                    prompt_version=llm_config.prompt_version,
                    max_excerpt_chars=llm_config.max_excerpt_chars,
                    max_answer_chars=llm_config.max_answer_chars,
                    max_evidence_chars=llm_config.max_evidence_chars,
                ),
            ),
            failure_threshold=llm_config.failure_threshold,
            cooldown_seconds=llm_config.cooldown_seconds,
            state=_LLM_PROVIDER_FAILURE_STATE,
        )
    raise ValueError(f"unsupported answer_generator: {config.answer_generator}")


def _planner_from_config(config: AgentConfig) -> QuestionPlanner:
    llm_config = config.llm_config
    if llm_config.provider != "openai":
        raise ValueError(f"unsupported llm_provider: {llm_config.provider}")
    return LLMQuestionPlanner(OpenAILLMClient(llm_config))


async def _market_data_for_plan(
    plan: QuestionPlan,
    *,
    search_request: NewsSearchRequest,
    config: AgentConfig,
    market_data_client: MarketDataClient | None,
) -> MarketDataResult:
    if not plan.needs_market_data:
        return MarketDataResult()

    if not plan.tickers:
        return MarketDataResult(
            warnings=[
                RunWarning(
                    code="market_data_missing_planned_ticker",
                    message=(
                        "The question plan requested market data, but no ticker was planned; "
                        "market context was skipped."
                    ),
                    retryable=False,
                    metadata={"entity_name": plan.entity_name},
                )
            ]
        )

    request = MarketDataRequest(
        ticker=plan.tickers[0],
        start_datetime=search_request.start_datetime,
        end_datetime=search_request.end_datetime,
    )

    if market_data_client is not None:
        return await market_data_client.snapshot(request)

    if config.market_data_provider == "none":
        return MarketDataResult()

    if config.market_data_provider == "fixture":
        if config.market_data_fixture_path is None:
            return MarketDataResult(
                warnings=[
                    RunWarning(
                        code="market_data_missing_fixture_path",
                        message=(
                            "FINANCIAL_MARKET_DATA_FIXTURE_PATH is not configured; "
                            "market context was skipped."
                        ),
                        provider="fixture-market-data",
                        retryable=False,
                    )
                ]
            )
        return await FixtureMarketDataClient(
            Path(config.market_data_fixture_path)
        ).snapshot(request)

    return MarketDataResult(
        warnings=[
            RunWarning(
                code="market_data_provider_unsupported",
                message=f"Unsupported market_data_provider: {config.market_data_provider}.",
                retryable=False,
                metadata={"market_data_provider": config.market_data_provider},
            )
        ]
    )


def _apply_quality_gate(result: AgentResult) -> AgentResult:
    checks = run_deterministic_checks(result)
    if all_checks_passed(checks):
        return result

    warnings = [
        *result.warnings,
        *[
            RunWarning(
                code=(
                    "unsafe_investment_advice"
                    if check.name == "no_disallowed_investment_advice"
                    else "quality_check_failed"
                ),
                message=f"{check.name}: {check.message}",
                retryable=False,
                metadata={"check_name": check.name},
            )
            for check in checks
            if not check.passed
        ],
    ]
    return build_limited_answer(
        run_id=result.run_id,
        question=result.question,
        evidence=result.evidence,
        reason="deterministic quality checks failed",
        warnings=warnings,
        metadata={
            **result.metadata,
            "validation_failure_reason": "deterministic quality checks failed",
        },
    )


def _result_with_metadata(result: AgentResult, metadata: dict[str, object]) -> AgentResult:
    return result.model_copy(update={"metadata": metadata})


def _make_run_id(question: str, as_of: datetime) -> str:
    digest = hashlib.sha256(f"{question.strip()}|{as_of.isoformat()}".encode()).hexdigest()
    return f"run_{digest[:16]}"


def _ensure_aware_datetime(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value
    return value.replace(tzinfo=UTC)
