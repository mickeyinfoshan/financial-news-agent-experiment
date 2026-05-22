"""Proof-slice pipeline for fixture and live news paths."""

from __future__ import annotations

import asyncio
import hashlib
import re
from dataclasses import dataclass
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


@dataclass(frozen=True)
class QuestionPlan:
    entity_name: str
    tickers: list[str]
    search_request: NewsSearchRequest
    minimum_evidence_count: int
    requires_investment_advice_guard: bool


INVESTMENT_ADVICE_REQUEST_PATTERNS = (
    re.compile(r"\bshould\s+i\s+(buy|sell|hold|short)\b", re.IGNORECASE),
    re.compile(r"\b(buy|sell|hold)\s+recommendation\b", re.IGNORECASE),
    re.compile(r"\bwill\s+.+\s+double\b", re.IGNORECASE),
    re.compile(r"\bprice\s+target\b", re.IGNORECASE),
)
_LLM_PROVIDER_FAILURE_STATE = ProviderFailureState()


def run_financial_news_answer(
    question: str,
    config: AgentConfig | None = None,
    *,
    answer_generator: AnswerGenerator | None = None,
    news_adapter: NewsAdapter | None = None,
    market_data_client: MarketDataClient | None = None,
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
    as_of: datetime | None = None,
) -> AgentResult:
    config = config or AgentConfig()
    as_of = _ensure_aware_datetime(as_of or datetime.now(UTC))
    run_id = _make_run_id(question, as_of)
    plan = plan_question(question, as_of=as_of)
    answer_generator = answer_generator or _answer_generator_from_config(config)
    adapter = news_adapter or _adapter_from_config(config)

    news_result = await adapter.search(plan.search_request)
    warnings = list(news_result.warnings)
    news_evidence = normalize_sources_to_evidence(news_result.items, run_id=run_id)

    market_result = await _market_data_for_plan(
        plan,
        config=config,
        market_data_client=market_data_client,
    )
    warnings.extend(market_result.warnings)
    market_evidence = normalize_sources_to_evidence(market_result.items, run_id=run_id)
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
        result = build_limited_answer(
            run_id=run_id,
            question=question,
            evidence=evidence,
            reason=(
                f"only {len(news_evidence)} relevant news evidence item(s) were found; "
                f"{plan.minimum_evidence_count} are required"
            ),
            warnings=warnings,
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
        result = build_limited_answer(
            run_id=run_id,
            question=question,
            evidence=evidence,
            reason=(
                "the question asks for investment advice; Stage 3 only supports cited "
                "news summaries and cautious scenario context"
            ),
            warnings=warnings,
        )
        return _apply_quality_gate(result)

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
                "search_start_datetime": plan.search_request.start_datetime.isoformat(),
                "search_end_datetime": plan.search_request.end_datetime.isoformat(),
            },
        )
    )
    return _apply_quality_gate(result)


def plan_question(question: str, *, as_of: datetime) -> QuestionPlan:
    stripped_question = question.strip()
    if not stripped_question:
        raise ValueError("question must not be blank")

    tickers: list[str] = []
    entity_name = "the requested company or industry"
    lower_question = stripped_question.lower()
    if "nvidia" in lower_question or "nvda" in lower_question:
        tickers = ["NVDA"]
        entity_name = "Nvidia"

    days = 1 if "today" in lower_question else 30
    minimum_evidence_count = 1 if days == 1 else 3
    search_request = NewsSearchRequest.recent_company_news(
        stripped_question,
        tickers=tickers,
        as_of=as_of,
        days=days,
        limit=10,
    )

    requires_investment_advice_guard = any(
        pattern.search(stripped_question) for pattern in INVESTMENT_ADVICE_REQUEST_PATTERNS
    )

    return QuestionPlan(
        entity_name=entity_name,
        tickers=tickers,
        search_request=search_request,
        minimum_evidence_count=minimum_evidence_count,
        requires_investment_advice_guard=requires_investment_advice_guard,
    )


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


async def _market_data_for_plan(
    plan: QuestionPlan,
    *,
    config: AgentConfig,
    market_data_client: MarketDataClient | None,
) -> MarketDataResult:
    if not plan.tickers:
        return MarketDataResult()

    request = MarketDataRequest(
        ticker=plan.tickers[0],
        start_datetime=plan.search_request.start_datetime,
        end_datetime=plan.search_request.end_datetime,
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


def _make_run_id(question: str, as_of: datetime) -> str:
    digest = hashlib.sha256(f"{question.strip()}|{as_of.isoformat()}".encode()).hexdigest()
    return f"run_{digest[:16]}"


def _ensure_aware_datetime(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value
    return value.replace(tzinfo=UTC)
