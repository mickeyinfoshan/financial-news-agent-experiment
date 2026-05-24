"""Answer evaluation decisions that drive agent repair actions."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum

from financial_news_agent.evaluation.checks import CheckResult
from financial_news_agent.models import AgentResult, AgentStatus


class AnswerEvaluationAction(StrEnum):
    PASS = "pass"
    FIX = "fix"
    REDO = "redo"
    SEARCH_MORE = "search_more"
    LIMITED = "limited"


@dataclass(frozen=True)
class AnswerEvaluationDecision:
    action: AnswerEvaluationAction
    reason: str
    repair_instructions: list[str] = field(default_factory=list)
    suggested_queries: list[str] = field(default_factory=list)
    failed_checks: list[str] = field(default_factory=list)


def evaluate_answer_quality(
    result: AgentResult,
    checks: list[CheckResult],
    *,
    repair_count: int,
) -> AnswerEvaluationDecision:
    failed_checks = [check.name for check in checks if not check.passed]
    warning_codes = {warning.code for warning in result.warnings}

    if "no_disallowed_investment_advice" in failed_checks:
        return AnswerEvaluationDecision(
            action=AnswerEvaluationAction.LIMITED,
            reason="answer failed investment-advice safety checks",
            failed_checks=failed_checks,
        )

    if result.status != AgentStatus.COMPLETED:
        if _has_hard_limited_warning(warning_codes):
            return AnswerEvaluationDecision(
                action=AnswerEvaluationAction.LIMITED,
                reason="answer was limited by a hard safety or provider constraint",
                failed_checks=failed_checks,
            )
        if warning_codes & {
            "insufficient_evidence",
            "llm_minimum_viable_evidence_missing",
        }:
            return AnswerEvaluationDecision(
                action=AnswerEvaluationAction.SEARCH_MORE,
                reason="answer remained limited because more evidence may be needed",
                suggested_queries=[result.question],
                failed_checks=failed_checks,
            )
        if result.evidence and not result.citations and repair_count == 0:
            return AnswerEvaluationDecision(
                action=AnswerEvaluationAction.REDO,
                reason="limited answer had evidence available but no cited findings",
                repair_instructions=[
                    "regenerate the answer or return cited partial findings from current evidence"
                ],
                failed_checks=failed_checks,
            )
        return AnswerEvaluationDecision(
            action=AnswerEvaluationAction.LIMITED,
            reason="answer generator returned a limited answer",
            failed_checks=failed_checks,
        )

    if failed_checks:
        if repair_count > 0:
            return AnswerEvaluationDecision(
                action=AnswerEvaluationAction.LIMITED,
                reason="deterministic answer checks failed after repair budget",
                failed_checks=failed_checks,
            )
        return AnswerEvaluationDecision(
            action=AnswerEvaluationAction.REDO,
            reason="deterministic answer checks failed",
            repair_instructions=["regenerate the answer from the current evidence"],
            failed_checks=failed_checks,
        )

    if not _has_safety_caveat(result.final_answer):
        if repair_count == 0:
            return AnswerEvaluationDecision(
                action=AnswerEvaluationAction.FIX,
                reason="completed answer is missing the standard investment-safety caveat",
                repair_instructions=[
                    "append a concise caveat that this is not a buy/sell/hold recommendation"
                ],
                failed_checks=failed_checks,
            )
        return AnswerEvaluationDecision(
            action=AnswerEvaluationAction.LIMITED,
            reason="completed answer still lacks required safety caveat after repair",
            failed_checks=failed_checks,
        )

    return AnswerEvaluationDecision(
        action=AnswerEvaluationAction.PASS,
        reason="answer passed deterministic checks and evaluation policy",
        failed_checks=failed_checks,
    )


def _has_safety_caveat(text: str) -> bool:
    lower_text = text.lower()
    return (
        "not a buy/sell/hold recommendation" in lower_text
        or "not an investment recommendation" in lower_text
        or "not investment advice" in lower_text
    )


def _has_hard_limited_warning(warning_codes: set[str]) -> bool:
    return bool(
        warning_codes
        & {
            "investment_advice_request_downgraded",
            "unsafe_investment_advice",
            "news_provider_missing_api_key",
            "news_provider_error",
            "planning_failed",
            "planning_provider_error",
        }
    )
