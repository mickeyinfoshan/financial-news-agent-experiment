"""Evidence sufficiency decisions for the agentic research loop."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum

from financial_news_agent.adapters.news import NewsSearchRequest
from financial_news_agent.agent.market_context import (
    market_context_subject,
    requested_market_date,
    requires_same_day_market_context,
)
from financial_news_agent.models import EvidenceItem, RunWarning
from financial_news_agent.planning import QuestionPlan

MAX_SEARCH_MORE_ATTEMPTS = 2


class SufficiencyAction(StrEnum):
    SUFFICIENT = "sufficient"
    PARTIAL = "partial"
    SEARCH_MORE = "search_more"
    LIMITED = "limited"


class EvidenceGapReason(StrEnum):
    LOW_EVIDENCE_COUNT = "low_evidence_count"
    NARROW_EVIDENCE_WINDOW = "narrow_evidence_window"
    ENTITY_OR_TICKER_MISMATCH = "entity_or_ticker_mismatch"
    PROVIDER_INCOMPLETE = "provider_incomplete"
    MARKET_DATA_UNAVAILABLE = "market_data_unavailable"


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
    market_evidence: list[EvidenceItem] | None = None,
    warnings: list[RunWarning],
    search_request: NewsSearchRequest,
    as_of: datetime,
    search_attempts: int,
) -> EvidenceSufficiencyDecision:
    market_evidence = market_evidence or []
    provider_blocking_warning = _blocking_provider_warning(warnings)
    provider_gap_warning = _provider_gap_warning(warnings)
    if provider_blocking_warning is not None and not news_evidence:
        if _can_search_more(search_attempts) and _has_retrieval_expansion(plan):
            return _search_more_decision(
                plan,
                (
                    "news provider did not return a usable evidence set, but the "
                    "plan has alternate retrieval terms to try"
                ),
                gap_reason=EvidenceGapReason.PROVIDER_INCOMPLETE,
                search_attempts=search_attempts,
                provider_warning=provider_blocking_warning,
            )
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
    if entity_mismatch and _can_search_more(search_attempts):
        return _search_more_decision(
            plan,
            "retrieved evidence did not clearly match the planned ticker",
            gap_reason=EvidenceGapReason.ENTITY_OR_TICKER_MISMATCH,
            search_attempts=search_attempts,
            provider_warning=provider_gap_warning,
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

    market_context_gap = _same_day_market_context_gap(
        plan=plan,
        market_evidence=market_evidence,
        warnings=warnings,
        search_request=search_request,
    )
    if market_context_gap is not None:
        market_context_warning = RunWarning(
            code="market_data_context_missing",
            message=market_context_gap,
            retryable=False,
            metadata={
                "requested_date": requested_market_date(search_request),
                "subject": market_context_subject(plan),
            },
        )
        if not news_evidence:
            return EvidenceSufficiencyDecision(
                action=SufficiencyAction.LIMITED,
                reason=market_context_gap,
                warnings=[
                    market_context_warning,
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
                    ),
                ],
                metadata={
                    "gap_reason": EvidenceGapReason.MARKET_DATA_UNAVAILABLE.value,
                    "requested_date": requested_market_date(search_request),
                    "market_evidence_count": len(market_evidence),
                    "news_evidence_count": len(news_evidence),
                    "minimum_evidence_count": plan.minimum_evidence_count,
                },
            )
        return _partial_decision(
            market_context_gap,
            warning=market_context_warning,
            gap_reason=EvidenceGapReason.MARKET_DATA_UNAVAILABLE,
            metadata={
                "requested_date": requested_market_date(search_request),
                "market_evidence_count": len(market_evidence),
            },
        )

    if len(news_evidence) < plan.minimum_evidence_count:
        if _can_search_more(search_attempts):
            return _search_more_decision(
                plan,
                (
                    f"only {len(news_evidence)} relevant news evidence item(s) were "
                    f"found; {plan.minimum_evidence_count} are required"
                ),
                gap_reason=EvidenceGapReason.LOW_EVIDENCE_COUNT,
                search_attempts=search_attempts,
                provider_warning=provider_gap_warning,
            )
        if news_evidence:
            return _partial_decision(
                (
                    f"only {len(news_evidence)} relevant news evidence item(s) were "
                    f"found; {plan.minimum_evidence_count} are required"
                ),
                warning=RunWarning(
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
                ),
                gap_reason=EvidenceGapReason.LOW_EVIDENCE_COUNT,
                metadata={
                    "news_evidence_count": len(news_evidence),
                    "minimum_evidence_count": plan.minimum_evidence_count,
                },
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
    if narrow_window_reason is not None and _can_search_more(search_attempts):
        return _search_more_decision(
            plan,
            narrow_window_reason,
            gap_reason=EvidenceGapReason.NARROW_EVIDENCE_WINDOW,
            search_attempts=search_attempts,
            provider_warning=provider_gap_warning,
            search_request=search_request,
        )
    if narrow_window_reason is not None:
        return _partial_decision(
            narrow_window_reason,
            warning=RunWarning(
                code="evidence_window_too_narrow",
                message=narrow_window_reason,
                retryable=False,
                metadata={"days": plan.days},
            ),
            gap_reason=EvidenceGapReason.NARROW_EVIDENCE_WINDOW,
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


def _partial_decision(
    reason: str,
    *,
    warning: RunWarning,
    gap_reason: EvidenceGapReason,
    metadata: dict[str, object] | None = None,
) -> EvidenceSufficiencyDecision:
    return EvidenceSufficiencyDecision(
        action=SufficiencyAction.PARTIAL,
        reason=reason,
        warnings=[warning],
        metadata={
            **(metadata or {}),
            "gap_reason": gap_reason.value,
            "answerability": "partial",
            "coverage_caveat": reason,
        },
    )


def _search_more_decision(
    plan: QuestionPlan,
    reason: str,
    *,
    gap_reason: EvidenceGapReason,
    search_attempts: int,
    provider_warning: RunWarning | None = None,
    search_request: NewsSearchRequest | None = None,
) -> EvidenceSufficiencyDecision:
    suggested_queries = _follow_up_queries(
        plan,
        gap_reason,
        provider_warning=provider_warning,
        search_request=search_request,
    )
    suggested_query = suggested_queries[0]
    metadata: dict[str, object] = {
        "gap_reason": gap_reason.value,
        "search_attempts": search_attempts,
        "max_search_more_attempts": MAX_SEARCH_MORE_ATTEMPTS,
        "suggested_query": suggested_query,
        "suggested_queries": list(suggested_queries),
        "original_query": plan.search_query,
        "alternate_query": suggested_query,
        "repair_reason": _repair_reason(gap_reason, provider_warning),
    }
    if provider_warning is not None:
        metadata["provider_warning_code"] = provider_warning.code
        metadata["provider"] = provider_warning.provider
    return EvidenceSufficiencyDecision(
        action=SufficiencyAction.SEARCH_MORE,
        reason=reason,
        suggested_queries=list(suggested_queries),
        warnings=[
            RunWarning(
                code="evidence_search_more",
                message=f"Evidence sufficiency requested another search: {reason}.",
                retryable=True,
                metadata={
                    **metadata,
                },
            )
        ],
        metadata=metadata,
    )


def _can_search_more(search_attempts: int) -> bool:
    return search_attempts < MAX_SEARCH_MORE_ATTEMPTS


def _follow_up_queries(
    plan: QuestionPlan,
    gap_reason: EvidenceGapReason,
    *,
    provider_warning: RunWarning | None = None,
    search_request: NewsSearchRequest | None = None,
) -> list[str]:
    base = _entity_query_base(plan)
    local_language_terms = _local_language_follow_up_terms(plan)
    if _should_use_provider_repair_query(provider_warning):
        candidates = [
            *local_language_terms,
            (
                f"{base} financial news earnings revenue guidance regulation demand "
                "market reaction"
            ),
            f"{base} last {plan.days} days financial news analyst investor reaction",
            f"{base} business update results competition outlook",
        ]
    elif gap_reason == EvidenceGapReason.NARROW_EVIDENCE_WINDOW:
        candidates = [
            *local_language_terms,
            *_dated_window_repair_queries(plan, search_request),
            (
                f"{base} last {plan.days} days timeline financial news earnings "
                "revenue guidance regulation demand market reaction"
            ),
            (
                f"{base} last {plan.days} days major developments stock reaction "
                "earnings analyst news"
            ),
            (
                f"{base} last {plan.days} days business updates product regulatory "
                "competition"
            ),
        ]
    elif gap_reason == EvidenceGapReason.LOW_EVIDENCE_COUNT:
        if plan.tickers or _has_planned_entity(plan):
            candidates = [
                *local_language_terms,
                (
                    f"{base} financial news earnings revenue guidance regulation "
                    "demand market reaction"
                ),
                f"{base} latest company updates stock reaction analyst earnings",
                f"{base} business outlook competition regulation product news",
            ]
        else:
            candidates = [
                *local_language_terms,
                f"{base} reports sources",
                f"{base} latest financial news",
                f"{base} major companies policy demand margin pressure",
            ]
    elif gap_reason == EvidenceGapReason.ENTITY_OR_TICKER_MISMATCH:
        candidates = [
            *local_language_terms,
            f"{base} company news ticker-specific financial update",
            f"{base} ticker news earnings guidance stock reaction",
            f"{base} official company business updates",
        ]
    else:
        candidates = [
            *local_language_terms,
            f"{base} financial news latest developments",
            f"{base} business update market reaction",
        ]
    seen_queries = [search_request.query] if search_request is not None else []
    return _unique_follow_up_queries(
        plan.search_query,
        candidates,
        seen_queries=seen_queries,
    )


def _local_language_follow_up_terms(plan: QuestionPlan) -> list[str]:
    terms: list[str] = []
    seen: set[str] = set()
    candidates = [
        term
        for term in plan.alternate_search_terms
        if _is_focused_cjk_query_term(term)
    ]
    for term in sorted(candidates, key=len, reverse=True):
        normalized = _normalize_query(term)
        if normalized in seen:
            continue
        terms.append(term)
        seen.add(normalized)
    return terms


def _is_focused_cjk_query_term(term: str) -> bool:
    stripped = term.strip()
    return 2 <= len(stripped) <= 10 and _contains_cjk(stripped)


def _dated_window_repair_queries(
    plan: QuestionPlan,
    search_request: NewsSearchRequest | None,
) -> list[str]:
    if (
        search_request is None
        or search_request.start_datetime is None
        or search_request.end_datetime is None
        or plan.days < 21
        or not plan.tickers
    ):
        return []
    base = _entity_query_base(plan)
    early_end = search_request.start_datetime + timedelta(days=max(1, int(plan.days * 0.5)))
    if early_end >= search_request.end_datetime:
        return []
    after_date = search_request.start_datetime.date().isoformat()
    before_date = early_end.date().isoformat()
    return [
        (
            f"{base} earnings financial news stock reaction "
            f"after:{after_date} before:{before_date}"
        ),
        (
            f"{base} AI data center revenue guidance "
            f"after:{after_date} before:{before_date}"
        ),
    ]


def _unique_follow_up_queries(
    original: str,
    candidates: list[str],
    *,
    seen_queries: list[str] | None = None,
) -> list[str]:
    queries: list[str] = []
    seen = {_normalize_query(original)}
    seen.update(_normalize_query(query) for query in seen_queries or [])
    for candidate in candidates:
        query = _ensure_different_query(original, candidate)
        normalized = _normalize_query(query)
        if normalized in seen:
            continue
        queries.append(query)
        seen.add(normalized)
    return queries


def _repair_reason(
    gap_reason: EvidenceGapReason,
    provider_warning: RunWarning | None,
) -> str:
    if provider_warning is not None:
        return f"{provider_warning.provider or 'news provider'} returned {provider_warning.code}"
    return gap_reason.value


def _should_use_provider_repair_query(provider_warning: RunWarning | None) -> bool:
    return provider_warning is not None and provider_warning.code in {
        "news_provider_empty_results",
        "news_provider_auth_error",
        "news_provider_quota_error",
        "news_provider_unsupported",
    }


def _has_retrieval_expansion(plan: QuestionPlan) -> bool:
    return bool(
        plan.alternate_search_terms
        or plan.representative_entities
        or plan.representative_tickers
    )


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


def _contains_cjk(text: str) -> bool:
    return any("\u4e00" <= char <= "\u9fff" for char in text)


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


def _provider_gap_warning(warnings: list[RunWarning]) -> RunWarning | None:
    gap_codes = {
        "news_provider_empty_results",
    }
    return next((warning for warning in reversed(warnings) if warning.code in gap_codes), None)


def _same_day_market_context_gap(
    *,
    plan: QuestionPlan,
    market_evidence: list[EvidenceItem],
    warnings: list[RunWarning],
    search_request: NewsSearchRequest,
) -> str | None:
    if (
        market_evidence
        or not requires_same_day_market_context(plan, search_request)
    ):
        return None

    requested_date = requested_market_date(search_request) or "the requested date"
    subject = market_context_subject(plan)
    if any(warning.code == "market_data_non_trading_day" for warning in warnings):
        return (
            f"{requested_date} appears to be a weekend or non-trading day for "
            f"{subject}, so I cannot verify that the stock fell that day; news "
            "evidence can only be treated as background context"
        )
    if _market_data_gap_warning(warnings) is not None:
        return (
            f"same-day market data for {subject} on {requested_date} is unavailable "
            "or unverified, so news evidence alone cannot verify the price move"
        )
    return (
        f"same-day market data for {subject} on {requested_date} was not returned, "
        "so news evidence alone cannot verify the price move"
    )


def _market_data_gap_warning(warnings: list[RunWarning]) -> RunWarning | None:
    gap_codes = {
        "market_data_context_missing",
        "market_data_empty_results",
        "market_data_missing_fixture_path",
        "market_data_missing_planned_ticker",
        "market_data_non_trading_day",
        "market_data_provider_unsupported",
        "market_data_stale_results",
        "market_data_unavailable",
    }
    return next((warning for warning in reversed(warnings) if warning.code in gap_codes), None)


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
    minimum_span_days = _minimum_evidence_span_days(plan)
    if span_days < minimum_span_days:
        return (
            "retrieved evidence is too concentrated to explain the requested period "
            f"({span_days} days of coverage; at least {minimum_span_days} needed)"
        )
    return None


def _minimum_evidence_span_days(plan: QuestionPlan) -> int:
    if plan.days >= 21 and plan.tickers:
        return max(2, int(plan.days * 0.6))
    return 2
