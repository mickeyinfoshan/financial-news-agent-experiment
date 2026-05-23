"""Evidence sufficiency decisions for the agentic research loop."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from financial_news_agent.adapters.news import NewsSearchRequest
from financial_news_agent.models import EvidenceItem, RunWarning
from financial_news_agent.planning import QuestionPlan


class SufficiencyAction(StrEnum):
    SUFFICIENT = "sufficient"
    SEARCH_MORE = "search_more"
    LIMITED = "limited"


@dataclass(frozen=True)
class EvidenceSufficiencyDecision:
    action: SufficiencyAction
    reason: str
    suggested_queries: list[str] = field(default_factory=list)
    warnings: list[RunWarning] = field(default_factory=list)
    metadata: dict[str, object] = field(default_factory=dict)


def evaluate_evidence_sufficiency(
    *,
    plan: QuestionPlan,
    news_evidence: list[EvidenceItem],
    warnings: list[RunWarning],
    search_request: NewsSearchRequest,
    as_of: datetime,
    search_attempts: int,
) -> EvidenceSufficiencyDecision:
    provider_blocking_warning = _blocking_provider_warning(warnings)
    if provider_blocking_warning is not None:
        return EvidenceSufficiencyDecision(
            action=SufficiencyAction.LIMITED,
            reason="news provider did not return a usable evidence set",
            warnings=[
                RunWarning(
                    code="insufficient_evidence",
                    message=(
                        "No usable news evidence was available because the news provider "
                        "did not return a usable evidence set."
                    ),
                    retryable=False,
                    metadata={"blocking_warning_code": provider_blocking_warning.code},
                )
            ],
            metadata={"blocking_warning_code": provider_blocking_warning.code},
        )

    entity_mismatch = _ticker_mismatch(plan, news_evidence)
    if entity_mismatch and search_attempts == 0:
        return _search_more_decision(
            plan,
            "retrieved evidence did not clearly match the planned ticker",
            search_attempts=search_attempts,
        )
    if entity_mismatch:
        return EvidenceSufficiencyDecision(
            action=SufficiencyAction.LIMITED,
            reason="retrieved evidence did not clearly match the planned ticker",
            warnings=[
                RunWarning(
                    code="evidence_entity_mismatch",
                    message="Retrieved evidence did not clearly match the planned ticker.",
                    retryable=False,
                    metadata={"tickers": plan.tickers},
                )
            ],
            metadata={"tickers": plan.tickers},
        )

    timeframe_mismatch = _timeframe_mismatch(news_evidence, search_request)
    if timeframe_mismatch is not None:
        return EvidenceSufficiencyDecision(
            action=SufficiencyAction.LIMITED,
            reason=timeframe_mismatch,
            warnings=[
                RunWarning(
                    code="evidence_timeframe_mismatch",
                    message=timeframe_mismatch,
                    retryable=False,
                )
            ],
        )

    if len(news_evidence) < plan.minimum_evidence_count:
        if search_attempts == 0:
            return _search_more_decision(
                plan,
                (
                    f"only {len(news_evidence)} relevant news evidence item(s) were "
                    f"found; {plan.minimum_evidence_count} are required"
                ),
                search_attempts=search_attempts,
            )
        return EvidenceSufficiencyDecision(
            action=SufficiencyAction.LIMITED,
            reason=(
                f"only {len(news_evidence)} relevant news evidence item(s) were found; "
                f"{plan.minimum_evidence_count} are required"
            ),
            warnings=[
                RunWarning(
                    code="insufficient_evidence",
                    message=(
                        f"Only {len(news_evidence)} relevant news evidence item(s) "
                        f"were found; {plan.minimum_evidence_count} are required."
                    ),
                    retryable=False,
                    metadata={
                        "news_evidence_count": len(news_evidence),
                        "minimum_evidence_count": plan.minimum_evidence_count,
                    },
                )
            ],
            metadata={
                "news_evidence_count": len(news_evidence),
                "minimum_evidence_count": plan.minimum_evidence_count,
            },
        )

    narrow_window_reason = _narrow_evidence_window(plan, news_evidence, as_of)
    if narrow_window_reason is not None and search_attempts == 0:
        return _search_more_decision(
            plan,
            narrow_window_reason,
            search_attempts=search_attempts,
        )
    if narrow_window_reason is not None:
        return EvidenceSufficiencyDecision(
            action=SufficiencyAction.LIMITED,
            reason=narrow_window_reason,
            warnings=[
                RunWarning(
                    code="evidence_window_too_narrow",
                    message=narrow_window_reason,
                    retryable=False,
                    metadata={"days": plan.days},
                )
            ],
            metadata={"days": plan.days},
        )

    return EvidenceSufficiencyDecision(
        action=SufficiencyAction.SUFFICIENT,
        reason="retrieved evidence satisfies minimum mechanical sufficiency checks",
        metadata={
            "news_evidence_count": len(news_evidence),
            "minimum_evidence_count": plan.minimum_evidence_count,
        },
    )


def _search_more_decision(
    plan: QuestionPlan,
    reason: str,
    *,
    search_attempts: int,
) -> EvidenceSufficiencyDecision:
    suggested_query = _follow_up_query(plan)
    return EvidenceSufficiencyDecision(
        action=SufficiencyAction.SEARCH_MORE,
        reason=reason,
        suggested_queries=[suggested_query],
        warnings=[
            RunWarning(
                code="evidence_search_more",
                message=f"Evidence sufficiency requested another search: {reason}.",
                retryable=True,
                metadata={
                    "suggested_query": suggested_query,
                    "search_attempts": search_attempts,
                },
            )
        ],
        metadata={"search_attempts": search_attempts},
    )


def _follow_up_query(plan: QuestionPlan) -> str:
    if plan.tickers:
        return f"{plan.entity_name} {' '.join(plan.tickers)} recent financial news"
    return f"{plan.entity_name} recent financial news"


def _blocking_provider_warning(warnings: list[RunWarning]) -> RunWarning | None:
    blocking_codes = {
        "news_provider_missing_api_key",
        "news_provider_error",
        "news_provider_unsupported",
    }
    return next((warning for warning in warnings if warning.code in blocking_codes), None)


def _ticker_mismatch(plan: QuestionPlan, evidence: list[EvidenceItem]) -> bool:
    if not plan.tickers or not evidence:
        return False
    expected = {ticker.upper() for ticker in plan.tickers}
    for item in evidence:
        symbols = {
            str(symbol).upper()
            for symbol in item.metadata.get("symbols", [])
            if str(symbol).strip()
        }
        searchable = f"{item.title or ''} {item.excerpt}".upper()
        if expected & symbols or any(ticker in searchable for ticker in expected):
            return False
    return True


def _timeframe_mismatch(
    evidence: list[EvidenceItem],
    request: NewsSearchRequest,
) -> str | None:
    if not evidence:
        return None
    if request.start_datetime and all(
        item.published_at and item.published_at < request.start_datetime for item in evidence
    ):
        return "all retrieved evidence predates the requested search window"
    if request.end_datetime and all(
        item.published_at and item.published_at > request.end_datetime for item in evidence
    ):
        return "all retrieved evidence is after the requested search window"
    return None


def _narrow_evidence_window(
    plan: QuestionPlan,
    evidence: list[EvidenceItem],
    as_of: datetime,
) -> str | None:
    del as_of
    dated = sorted(item.published_at for item in evidence if item.published_at is not None)
    if plan.days < 7 or len(dated) < plan.minimum_evidence_count:
        return None
    span_days = (dated[-1] - dated[0]).days
    if span_days < 2:
        return "retrieved evidence is too concentrated to explain the requested period"
    return None
