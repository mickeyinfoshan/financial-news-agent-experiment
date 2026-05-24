"""Proof-slice pipeline for fixture and live news paths."""

from __future__ import annotations

import asyncio
import hashlib
from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.adapters.market_data import MarketDataClient
from financial_news_agent.adapters.news import (
    FinnhubNewsAdapter,
    FixtureNewsAdapter,
    GoogleNewsRssAdapter,
    MarketauxNewsAdapter,
    MultiSourceNewsAdapter,
    NewsAdapter,
)
from financial_news_agent.agent import AgentOrchestrator
from financial_news_agent.answering import (
    AnswerGenerator,
    DegradingAnswerGenerator,
    LLMAnswerGenerator,
    PromptBuilderConfig,
    ProviderFailureState,
    TemplateAnswerGenerator,
)
from financial_news_agent.config import AgentConfig
from financial_news_agent.llm import OpenAILLMClient
from financial_news_agent.models import AgentResult
from financial_news_agent.planning import (
    LLMQuestionPlanner,
    QuestionPlan,
    QuestionPlanner,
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
    answer_generator = answer_generator or _answer_generator_from_config(config)
    adapter = news_adapter or _adapter_from_config(config)
    return await AgentOrchestrator(
        run_id=run_id,
        question=question,
        config=config,
        planner=planner,
        news_adapter=adapter,
        answer_generator=answer_generator,
        market_data_client=market_data_client,
        as_of=as_of,
    ).run()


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
        if config.news_provider == "marketaux":
            return MarketauxNewsAdapter(
                api_key=config.marketaux_api_key,
                timeout_seconds=config.request_timeout_seconds,
            )
        if config.news_provider == "google_news_rss":
            return GoogleNewsRssAdapter(
                timeout_seconds=config.request_timeout_seconds,
            )
        if config.news_provider == "multi":
            return MultiSourceNewsAdapter(
                [
                    FinnhubNewsAdapter(
                        api_key=config.finnhub_api_key,
                        timeout_seconds=config.request_timeout_seconds,
                    ),
                    MarketauxNewsAdapter(
                        api_key=config.marketaux_api_key,
                        timeout_seconds=config.request_timeout_seconds,
                    ),
                    GoogleNewsRssAdapter(
                        timeout_seconds=config.request_timeout_seconds,
                    ),
                ]
            )
        raise ValueError(f"unsupported news_provider: {config.news_provider}")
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


def _make_run_id(question: str, as_of: datetime) -> str:
    digest = hashlib.sha256(f"{question.strip()}|{as_of.isoformat()}".encode()).hexdigest()
    return f"run_{digest[:16]}"


def _ensure_aware_datetime(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value
    return value.replace(tzinfo=UTC)
