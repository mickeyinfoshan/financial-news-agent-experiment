"""Proof-slice pipeline for fixture and live news paths."""

from __future__ import annotations

import asyncio
import hashlib
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from financial_news_agent.adapters.news import (
    FinnhubNewsAdapter,
    FixtureNewsAdapter,
    NewsAdapter,
    NewsSearchRequest,
)
from financial_news_agent.answering import build_cited_answer, build_limited_answer
from financial_news_agent.config import AgentConfig
from financial_news_agent.evaluation.checks import all_checks_passed, run_deterministic_checks
from financial_news_agent.evidence import normalize_sources_to_evidence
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


def run_financial_news_answer(
    question: str,
    config: AgentConfig | None = None,
    *,
    news_adapter: NewsAdapter | None = None,
    as_of: datetime | None = None,
) -> AgentResult:
    """Run the fixture-backed proof slice from a synchronous caller."""

    return asyncio.run(
        run_financial_news_answer_async(
            question,
            config,
            news_adapter=news_adapter,
            as_of=as_of,
        )
    )


async def run_financial_news_answer_async(
    question: str,
    config: AgentConfig | None = None,
    *,
    news_adapter: NewsAdapter | None = None,
    as_of: datetime | None = None,
) -> AgentResult:
    config = config or AgentConfig()
    as_of = _ensure_aware_datetime(as_of or datetime.now(UTC))
    run_id = _make_run_id(question, as_of)
    plan = plan_question(question, as_of=as_of)
    adapter = news_adapter or _adapter_from_config(config)

    news_result = await adapter.search(plan.search_request)
    warnings = list(news_result.warnings)
    evidence = normalize_sources_to_evidence(news_result.items, run_id=run_id)

    if len(evidence) < plan.minimum_evidence_count:
        warnings.append(
            RunWarning(
                code="insufficient_evidence",
                message=(
                    f"Only {len(evidence)} relevant evidence item(s) were found; "
                    f"{plan.minimum_evidence_count} are required."
                ),
                retryable=False,
                metadata={
                    "evidence_count": len(evidence),
                    "minimum_evidence_count": plan.minimum_evidence_count,
                },
            )
        )
        result = build_limited_answer(
            run_id=run_id,
            question=question,
            evidence=evidence,
            reason=(
                f"only {len(evidence)} relevant evidence item(s) were found; "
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

    result = build_cited_answer(
        run_id=run_id,
        question=question,
        evidence=evidence,
        entity_name=plan.entity_name,
        warnings=warnings,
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


def _apply_quality_gate(result: AgentResult) -> AgentResult:
    checks = run_deterministic_checks(result)
    if all_checks_passed(checks):
        return result

    warnings = [
        *result.warnings,
        *[
            RunWarning(
                code="quality_check_failed",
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
    )


def _make_run_id(question: str, as_of: datetime) -> str:
    digest = hashlib.sha256(f"{question.strip()}|{as_of.isoformat()}".encode()).hexdigest()
    return f"run_{digest[:16]}"


def _ensure_aware_datetime(value: datetime) -> datetime:
    if value.tzinfo is not None:
        return value
    return value.replace(tzinfo=UTC)
