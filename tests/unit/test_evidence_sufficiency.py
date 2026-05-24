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
    entity_name: str | None = None,
    search_query: str = "Nvidia recent news",
) -> QuestionPlan:
    return QuestionPlan(
        entity_name=entity_name or ("Nvidia" if tickers else "the requested industry"),
        tickers=tickers or [],
        search_query=search_query,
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
    final_decision = evaluate_evidence_sufficiency(
        plan=plan(tickers=["NVDA"]),
        news_evidence=[],
        warnings=[],
        search_request=request(),
        as_of=AS_OF,
        search_attempts=2,
    )

    assert first_decision.action == SufficiencyAction.SEARCH_MORE
    assert len(first_decision.suggested_queries) > 1
    assert first_decision.metadata["gap_reason"] == EvidenceGapReason.LOW_EVIDENCE_COUNT.value
    assert first_decision.suggested_queries[0] != request().query
    assert "Nvidia" in first_decision.suggested_queries[0]
    assert "Nvidia" in first_decision.suggested_queries[1]
    assert first_decision.metadata["original_query"] == "Nvidia recent news"
    assert first_decision.metadata["alternate_query"] == first_decision.suggested_queries[0]
    assert first_decision.metadata["suggested_queries"] == first_decision.suggested_queries
    assert first_decision.metadata["max_search_more_attempts"] == 2
    assert first_decision.metadata["repair_reason"] == "low_evidence_count"
    assert second_decision.action == SufficiencyAction.SEARCH_MORE
    assert len(second_decision.suggested_queries) > 1
    assert final_decision.action == SufficiencyAction.LIMITED
    assert final_decision.warnings[0].code == "insufficient_evidence"


def test_marketaux_empty_results_use_provider_repair_query() -> None:
    decision = evaluate_evidence_sufficiency(
        plan=plan(
            tickers=[],
            entity_name="Meta Platforms",
            search_query="What happened to Meta over the last month?",
        ),
        news_evidence=[],
        warnings=[
            RunWarning(
                code="news_provider_empty_results",
                message="Marketaux news returned no usable articles for the request.",
                provider="marketaux",
                retryable=False,
            )
        ],
        search_request=NewsSearchRequest.recent_company_news(
            "What happened to Meta over the last month?",
            tickers=[],
            as_of=AS_OF,
            days=30,
        ),
        as_of=AS_OF,
        search_attempts=0,
    )

    assert decision.action == SufficiencyAction.SEARCH_MORE
    assert len(decision.suggested_queries) > 1
    assert decision.suggested_queries[0] != "What happened to Meta over the last month?"
    assert "Meta Platforms financial news" in decision.suggested_queries[0]
    assert "earnings" in decision.suggested_queries[0]
    assert "revenue" in decision.suggested_queries[0]
    assert "market reaction" in decision.suggested_queries[0]
    assert "reports sources" not in decision.suggested_queries[0]
    assert decision.metadata["provider_warning_code"] == "news_provider_empty_results"
    assert decision.metadata["provider"] == "marketaux"
    assert decision.metadata["original_query"] == "What happened to Meta over the last month?"
    assert decision.metadata["alternate_query"] == decision.suggested_queries[0]
    assert decision.metadata["repair_reason"] == (
        "marketaux returned news_provider_empty_results"
    )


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
    final_decision = evaluate_evidence_sufficiency(
        plan=plan(tickers=["NVDA"], minimum_evidence_count=3),
        news_evidence=narrow_evidence,
        warnings=[],
        search_request=request(days=30),
        as_of=AS_OF,
        search_attempts=2,
    )

    assert first_decision.action == SufficiencyAction.SEARCH_MORE
    assert (
        first_decision.metadata["gap_reason"]
        == EvidenceGapReason.NARROW_EVIDENCE_WINDOW.value
    )
    assert first_decision.suggested_queries[0] != request().query
    assert "after:2026-04-21 before:2026-05-06" in first_decision.suggested_queries[0]
    assert len(first_decision.suggested_queries) > 1
    assert second_decision.action == SufficiencyAction.SEARCH_MORE
    assert final_decision.action == SufficiencyAction.PARTIAL
    assert final_decision.warnings[0].code == "evidence_window_too_narrow"
    assert final_decision.metadata["answerability"] == "partial"
    assert final_decision.metadata["coverage_caveat"] == (
        "retrieved evidence is too concentrated to explain the requested period "
        "(0 days of coverage; at least 18 needed)"
    )


def test_long_window_requires_broader_evidence_span() -> None:
    narrow_evidence = [
        evidence(f"ev_{index}", published_at=AS_OF - timedelta(days=index))
        for index in range(5)
    ]

    decision = evaluate_evidence_sufficiency(
        plan=plan(tickers=["NVDA"], days=30, minimum_evidence_count=3),
        news_evidence=narrow_evidence,
        warnings=[],
        search_request=request(days=30),
        as_of=AS_OF,
        search_attempts=0,
    )

    assert decision.action == SufficiencyAction.SEARCH_MORE
    assert (
        decision.metadata["gap_reason"]
        == EvidenceGapReason.NARROW_EVIDENCE_WINDOW.value
    )
    assert "after:2026-04-21 before:2026-05-06" in decision.suggested_queries[0]
    assert "4 days of coverage; at least 18 needed" in decision.reason


def test_low_evidence_after_search_can_be_partial_when_evidence_exists() -> None:
    thin_evidence = [
        evidence("ev_1", published_at=AS_OF - timedelta(days=1)),
    ]

    decision = evaluate_evidence_sufficiency(
        plan=plan(tickers=["NVDA"], minimum_evidence_count=3),
        news_evidence=thin_evidence,
        warnings=[],
        search_request=request(days=30),
        as_of=AS_OF,
        search_attempts=2,
    )

    assert decision.action == SufficiencyAction.PARTIAL
    assert decision.warnings[0].code == "insufficient_evidence"
    assert decision.metadata["answerability"] == "partial"
    assert decision.metadata["coverage_caveat"] == (
        "only 1 relevant news evidence item(s) were found; 3 are required"
    )


def test_same_day_market_move_without_market_data_returns_partial_gap() -> None:
    tesla_request = NewsSearchRequest.recent_company_news(
        "Tesla stock move today financial news",
        tickers=["TSLA"],
        as_of=AS_OF,
        days=1,
    )
    decision = evaluate_evidence_sufficiency(
        plan=plan(
            tickers=["TSLA"],
            days=1,
            minimum_evidence_count=1,
            entity_name="Tesla",
            search_query="Tesla stock move today financial news",
        ),
        news_evidence=[
            evidence("ev_tesla", published_at=AS_OF - timedelta(hours=1), symbols=["TSLA"])
        ],
        market_evidence=[],
        warnings=[
            RunWarning(
                code="market_data_unavailable",
                message="No market-data provider is configured.",
                retryable=False,
            )
        ],
        search_request=tesla_request,
        as_of=AS_OF,
        search_attempts=0,
    )

    assert decision.action == SufficiencyAction.PARTIAL
    assert decision.warnings[0].code == "market_data_context_missing"
    assert (
        decision.metadata["gap_reason"]
        == EvidenceGapReason.MARKET_DATA_UNAVAILABLE.value
    )
    assert decision.metadata["requested_date"] == "2026-05-21"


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
        search_attempts=2,
    )

    assert first_decision.action == SufficiencyAction.SEARCH_MORE
    assert (
        first_decision.metadata["gap_reason"]
        == EvidenceGapReason.ENTITY_OR_TICKER_MISMATCH.value
    )
    assert "ticker-specific" in first_decision.suggested_queries[0]
    assert len(first_decision.suggested_queries) > 1
    assert decision.action == SufficiencyAction.LIMITED
    assert decision.warnings[0].code == "evidence_entity_mismatch"


def test_provider_warning_does_not_hard_limit_when_usable_evidence_exists() -> None:
    useful_evidence = [
        evidence("ev_1", published_at=AS_OF - timedelta(days=3)),
        evidence("ev_2", published_at=AS_OF - timedelta(days=2)),
        evidence("ev_3", published_at=AS_OF - timedelta(days=1)),
    ]

    decision = evaluate_evidence_sufficiency(
        plan=plan(tickers=["NVDA"], days=3, minimum_evidence_count=3),
        news_evidence=useful_evidence,
        warnings=[
            RunWarning(
                code="news_provider_quota_error",
                message="Marketaux quota reached.",
                provider="marketaux",
                retryable=True,
            )
        ],
        search_request=request(days=3),
        as_of=AS_OF,
        search_attempts=0,
    )

    assert decision.action == SufficiencyAction.SUFFICIENT
