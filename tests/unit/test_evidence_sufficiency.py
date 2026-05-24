from datetime import UTC, datetime, timedelta

from financial_news_agent.adapters.news import NewsSearchRequest
from financial_news_agent.agent.sufficiency import (
    EvidenceGapReason,
    SufficiencyAction,
    evaluate_evidence_sufficiency,
)
from financial_news_agent.models import EvidenceItem, RunWarning, SourceType
from financial_news_agent.planning import QuestionPlan

AS_OF = datetime(2026, 5, 21, tzinfo=UTC)


def plan(
    *,
    tickers: list[str] | None = None,
    days: int = 30,
    minimum_evidence_count: int = 3,
) -> QuestionPlan:
    return QuestionPlan(
        entity_name="Nvidia" if tickers else "the requested industry",
        tickers=tickers or [],
        search_query="Nvidia recent news",
        days=days,
        minimum_evidence_count=minimum_evidence_count,
        needs_market_data=bool(tickers),
        requires_investment_advice_guard=False,
    )


def request(days: int = 30) -> NewsSearchRequest:
    return NewsSearchRequest.recent_company_news(
        "Nvidia recent news",
        tickers=["NVDA"],
        as_of=AS_OF,
        days=days,
    )


def evidence(
    evidence_id: str,
    *,
    published_at: datetime,
    symbols: list[str] | None = None,
) -> EvidenceItem:
    return EvidenceItem(
        evidence_id=evidence_id,
        run_id="run_test",
        source_type=SourceType.NEWS,
        provider="fixture",
        title="Fixture evidence",
        url_or_uri="https://example.com",
        published_at=published_at,
        retrieved_at=AS_OF,
        excerpt="Nvidia fixture evidence.",
        raw_payload_hash="a" * 64,
        metadata={"symbols": symbols or ["NVDA"]},
    )


def test_low_evidence_requests_search_more_before_limited() -> None:
    first_decision = evaluate_evidence_sufficiency(
        plan=plan(tickers=["NVDA"]),
        news_evidence=[],
        warnings=[],
        search_request=request(),
        as_of=AS_OF,
        search_attempts=0,
    )
    second_decision = evaluate_evidence_sufficiency(
        plan=plan(tickers=["NVDA"]),
        news_evidence=[],
        warnings=[],
        search_request=request(),
        as_of=AS_OF,
        search_attempts=1,
    )

    assert first_decision.action == SufficiencyAction.SEARCH_MORE
    assert first_decision.suggested_queries
    assert first_decision.metadata["gap_reason"] == EvidenceGapReason.LOW_EVIDENCE_COUNT.value
    assert first_decision.suggested_queries[0] != request().query
    assert "Nvidia" in first_decision.suggested_queries[0]
    assert second_decision.action == SufficiencyAction.LIMITED
    assert second_decision.warnings[0].code == "insufficient_evidence"


def test_timeframe_mismatch_returns_limited() -> None:
    old_evidence = [
        evidence("ev_old", published_at=AS_OF - timedelta(days=60)),
    ]

    decision = evaluate_evidence_sufficiency(
        plan=plan(tickers=["NVDA"], minimum_evidence_count=1),
        news_evidence=old_evidence,
        warnings=[],
        search_request=request(days=30),
        as_of=AS_OF,
        search_attempts=0,
    )

    assert decision.action == SufficiencyAction.LIMITED
    assert decision.warnings[0].code == "evidence_timeframe_mismatch"


def test_narrow_evidence_window_searches_once_then_limits() -> None:
    same_day = AS_OF - timedelta(days=1)
    narrow_evidence = [
        evidence(f"ev_{index}", published_at=same_day)
        for index in range(3)
    ]

    first_decision = evaluate_evidence_sufficiency(
        plan=plan(tickers=["NVDA"], minimum_evidence_count=3),
        news_evidence=narrow_evidence,
        warnings=[],
        search_request=request(days=30),
        as_of=AS_OF,
        search_attempts=0,
    )
    second_decision = evaluate_evidence_sufficiency(
        plan=plan(tickers=["NVDA"], minimum_evidence_count=3),
        news_evidence=narrow_evidence,
        warnings=[],
        search_request=request(days=30),
        as_of=AS_OF,
        search_attempts=1,
    )

    assert first_decision.action == SufficiencyAction.SEARCH_MORE
    assert (
        first_decision.metadata["gap_reason"]
        == EvidenceGapReason.NARROW_EVIDENCE_WINDOW.value
    )
    assert first_decision.suggested_queries[0] != request().query
    assert "last 30 days" in first_decision.suggested_queries[0]
    assert second_decision.action == SufficiencyAction.LIMITED
    assert second_decision.warnings[0].code == "evidence_window_too_narrow"


def test_ticker_mismatch_limits_after_search_more_attempt() -> None:
    mismatched = [
        evidence("ev_mismatch", published_at=AS_OF - timedelta(days=1), symbols=["TSLA"]),
        evidence("ev_mismatch_2", published_at=AS_OF - timedelta(days=2), symbols=["TSLA"]),
        evidence("ev_mismatch_3", published_at=AS_OF - timedelta(days=3), symbols=["TSLA"]),
    ]

    first_decision = evaluate_evidence_sufficiency(
        plan=plan(tickers=["NVDA"], minimum_evidence_count=3),
        news_evidence=mismatched,
        warnings=[],
        search_request=request(days=30),
        as_of=AS_OF,
        search_attempts=0,
    )
    decision = evaluate_evidence_sufficiency(
        plan=plan(tickers=["NVDA"], minimum_evidence_count=3),
        news_evidence=mismatched,
        warnings=[],
        search_request=request(days=30),
        as_of=AS_OF,
        search_attempts=1,
    )

    assert first_decision.action == SufficiencyAction.SEARCH_MORE
    assert (
        first_decision.metadata["gap_reason"]
        == EvidenceGapReason.ENTITY_OR_TICKER_MISMATCH.value
    )
    assert "ticker-specific" in first_decision.suggested_queries[0]
    assert decision.action == SufficiencyAction.LIMITED
    assert decision.warnings[0].code == "evidence_entity_mismatch"


def test_provider_warning_does_not_hard_limit_when_usable_evidence_exists() -> None:
    useful_evidence = [
        evidence("ev_1", published_at=AS_OF - timedelta(days=3)),
        evidence("ev_2", published_at=AS_OF - timedelta(days=2)),
        evidence("ev_3", published_at=AS_OF - timedelta(days=1)),
    ]

    decision = evaluate_evidence_sufficiency(
        plan=plan(tickers=["NVDA"], minimum_evidence_count=3),
        news_evidence=useful_evidence,
        warnings=[
            RunWarning(
                code="news_provider_quota_error",
                message="Marketaux quota reached.",
                provider="marketaux",
                retryable=True,
            )
        ],
        search_request=request(days=30),
        as_of=AS_OF,
        search_attempts=0,
    )

    assert decision.action == SufficiencyAction.SUFFICIENT
