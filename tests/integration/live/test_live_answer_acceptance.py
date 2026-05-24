import json
import os
from dataclasses import dataclass
from typing import Any

import pytest

from financial_news_agent.config import AgentConfig
from financial_news_agent.evaluation.checks import answer_citation_markers_resolve
from financial_news_agent.models import AgentResult, AgentStatus
from financial_news_agent.pipeline import run_financial_news_answer


@dataclass(frozen=True)
class AcceptanceCase:
    case_id: str
    question: str
    company_case: bool = False


ACCEPTANCE_CASES = (
    AcceptanceCase(
        case_id="meta_month",
        question="What happened to Meta over the last month?",
        company_case=True,
    ),
    AcceptanceCase(
        case_id="apple_month",
        question="What happened to Apple over the last month?",
        company_case=True,
    ),
    AcceptanceCase(
        case_id="baijiu_month",
        question="最近一个月白酒板块发生了什么？",
    ),
)


@pytest.mark.skipif(
    not os.getenv("FINANCIAL_LLM_API_KEY") or not os.getenv("MARKETAUX_API_KEY"),
    reason=(
        "FINANCIAL_LLM_API_KEY and MARKETAUX_API_KEY are required for live "
        "answer acceptance smoke."
    ),
)
@pytest.mark.parametrize("case", ACCEPTANCE_CASES, ids=[case.case_id for case in ACCEPTANCE_CASES])
def test_live_default_answer_acceptance(case: AcceptanceCase) -> None:
    result = run_financial_news_answer(
        case.question,
        AgentConfig(
            news_provider="multi",
            answer_generator="llm",
            market_data_provider="none",
        ),
    )
    snapshot = _snapshot(case, result)
    print(json.dumps(snapshot, ensure_ascii=False, indent=2))

    assert "fixture evidence" not in result.final_answer.lower()
    citation_check = answer_citation_markers_resolve(result)
    assert citation_check.passed, citation_check.message

    route = _final_route(result)
    if result.evidence:
        assert route != "hard_limited", snapshot
        assert result.citations, snapshot
    else:
        assert _has_concrete_gap(result), snapshot

    if case.company_case and result.evidence:
        assert route in {"completed", "partial_findings"}, snapshot


def _snapshot(case: AcceptanceCase, result: AgentResult) -> dict[str, Any]:
    trace = result.metadata.get("agent_trace", {})
    actions = trace.get("actions", []) if isinstance(trace, dict) else []
    return {
        "case_id": case.case_id,
        "question": case.question,
        "status": result.status.value,
        "route": _final_route(result),
        "providers": sorted({item.provider for item in result.evidence}),
        "warnings": [
            {
                "code": warning.code,
                "provider": warning.provider,
                "retryable": warning.retryable,
            }
            for warning in result.warnings
        ],
        "evidence_count": len(result.evidence),
        "citation_count": len(result.citations),
        "actions": [
            action.get("action_type")
            for action in actions
            if isinstance(action, dict)
        ],
        "query_usable_providers": [
            action.get("metadata", {}).get("query_usable_providers")
            for action in actions
            if (
                isinstance(action, dict)
                and action.get("action_type") in {"search_news", "search_more"}
            )
        ],
        "sources": [
            {
                "provider": item.provider,
                "title": item.title,
            }
            for item in result.evidence[:5]
        ],
        "answer_excerpt": result.final_answer[:1600],
    }


def _final_route(result: AgentResult) -> str:
    if result.status == AgentStatus.COMPLETED:
        return "completed"
    route = result.metadata.get("limited_route")
    if isinstance(route, str):
        return route
    return "limited"


def _has_concrete_gap(result: AgentResult) -> bool:
    warning_codes = {warning.code for warning in result.warnings}
    if warning_codes & {
        "insufficient_evidence",
        "news_provider_empty_results",
        "news_provider_missing_api_key",
        "news_provider_quota_error",
        "news_provider_auth_error",
        "news_provider_transport_error",
        "planning_failed",
        "planning_provider_error",
        "market_data_context_missing",
        "market_data_empty_results",
        "market_data_missing_planned_ticker",
        "market_data_non_trading_day",
        "market_data_unavailable",
    }:
        return True
    return "reason:" in result.final_answer.lower()
