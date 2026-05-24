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


class EvidenceGapReason(StrEnum):
    LOW_EVIDENCE_COUNT = "low_evidence_count"
    NARROW_EVIDENCE_WINDOW = "narrow_evidence_window"
    ENTITY_OR_TICKER_MISMATCH = "entity_or_ticker_mismatch"
    PROVIDER_INCOMPLETE = "provider_incomplete"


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
    if provider_blocking_warning is not None and not news_evidence:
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
            metadata={
                "blocking_warning_code": provider_blocking_warning.code,
                "gap_reason": EvidenceGapReason.PROVIDER_INCOMPLETE.value,
            },
        )

    entity_mismatch = _ticker_mismatch(plan, news_evidence)
    if entity_mismatch and search_attempts == 0:
        return _search_more_decision(
            plan,
            "retrieved evidence did not clearly match the planned ticker",
            gap_reason=EvidenceGapReason.ENTITY_OR_TICKER_MISMATCH,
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
            metadata={
                "tickers": plan.tickers,
                "gap_reason": EvidenceGapReason.ENTITY_OR_TICKER_MISMATCH.value,
            },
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
                gap_reason=EvidenceGapReason.LOW_EVIDENCE_COUNT,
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
                "gap_reason": EvidenceGapReason.LOW_EVIDENCE_COUNT.value,
                "news_evidence_count": len(news_evidence),
                "minimum_evidence_count": plan.minimum_evidence_count,
            },
        )

    narrow_window_reason = _narrow_evidence_window(plan, news_evidence, as_of)
    if narrow_window_reason is not None and search_attempts == 0:
        return _search_more_decision(
            plan,
            narrow_window_reason,
            gap_reason=EvidenceGapReason.NARROW_EVIDENCE_WINDOW,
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
            metadata={
                "days": plan.days,
                "gap_reason": EvidenceGapReason.NARROW_EVIDENCE_WINDOW.value,
            },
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
    gap_reason: EvidenceGapReason,
    search_attempts: int,
) -> EvidenceSufficiencyDecision:
    suggested_query = _follow_up_query(plan, gap_reason)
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
                    "gap_reason": gap_reason.value,
                    "suggested_query": suggested_query,
                    "search_attempts": search_attempts,
                },
            )
        ],
        metadata={
            "gap_reason": gap_reason.value,
            "search_attempts": search_attempts,
            "suggested_query": suggested_query,
        },
    )


def _follow_up_query(plan: QuestionPlan, gap_reason: EvidenceGapReason) -> str:
    base = _entity_query_base(plan)
    if gap_reason == EvidenceGapReason.NARROW_EVIDENCE_WINDOW:
        candidate = (
            f"{base} last {plan.days} days timeline financial news earnings regulation "
            "product market reaction"
        )
    elif gap_reason == EvidenceGapReason.LOW_EVIDENCE_COUNT:
        if plan.tickers:
            candidate = f"{base} financial news earnings market update latest developments"
        else:
            candidate = f"{base} reports sources"
    elif gap_reason == EvidenceGapReason.ENTITY_OR_TICKER_MISMATCH:
        candidate = f"{base} company news ticker-specific financial update"
    else:
        candidate = f"{base} financial news latest developments"
    return _ensure_different_query(plan.search_query, candidate)


def _entity_query_base(plan: QuestionPlan) -> str:
    if plan.tickers:
        return f"{plan.entity_name} {' '.join(plan.tickers)}"
    entity_name = plan.entity_name.strip()
    if _has_planned_entity(plan):
        return entity_name
    return plan.search_query


def _has_planned_entity(plan: QuestionPlan) -> bool:
    return bool(
        plan.entity_name.strip()
        and plan.entity_name.strip() != "the requested company or industry"
    )


def _ensure_different_query(original: str, candidate: str) -> str:
    normalized_original = _normalize_query(original)
    normalized_candidate = _normalize_query(candidate)
    if normalized_original != normalized_candidate:
        return candidate
    return f"{candidate} broader context"


def _normalize_query(query: str) -> str:
    return " ".join(query.lower().split())


def _blocking_provider_warning(warnings: list[RunWarning]) -> RunWarning | None:
    blocking_codes = {
        "news_provider_access_restricted",
        "news_provider_auth_error",
        "news_provider_missing_api_key",
        "news_provider_error",
        "news_provider_quota_error",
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
