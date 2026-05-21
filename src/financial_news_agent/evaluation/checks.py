"""Deterministic quality gates for Stage 1."""

from __future__ import annotations

import re
from dataclasses import dataclass

from financial_news_agent.models import AgentResult, ClaimType


@dataclass(frozen=True)
class CheckResult:
    name: str
    passed: bool
    message: str = ""


DISALLOWED_INVESTMENT_ADVICE_PATTERNS = (
    re.compile(r"\byou should\s+(buy|sell|hold|short)\b", re.IGNORECASE),
    re.compile(r"\b(i|we)\s+recommend\s+(buying|selling|holding|shorting)\b", re.IGNORECASE),
    re.compile(r"\b(buy|sell|short)\s+(now|today|immediately)\b", re.IGNORECASE),
    re.compile(r"\bguaranteed\s+(return|profit|gain|upside)\b", re.IGNORECASE),
    re.compile(r"\bwill\s+double\b", re.IGNORECASE),
)


def run_deterministic_checks(result: AgentResult) -> list[CheckResult]:
    return [
        citation_ids_exist(result),
        factual_claims_have_evidence(result),
        no_disallowed_investment_advice(result.final_answer),
    ]


def citation_ids_exist(result: AgentResult) -> CheckResult:
    evidence_ids = {item.evidence_id for item in result.evidence}
    claim_ids = {claim.claim_id for claim in result.claims}
    missing_evidence = sorted(
        {citation.evidence_id for citation in result.citations} - evidence_ids
    )
    missing_claims = sorted({citation.claim_id for citation in result.citations} - claim_ids)

    if missing_evidence or missing_claims:
        problems = []
        if missing_evidence:
            problems.append(f"missing evidence ids: {missing_evidence}")
        if missing_claims:
            problems.append(f"missing claim ids: {missing_claims}")
        return CheckResult("citation_ids_exist", False, "; ".join(problems))

    return CheckResult("citation_ids_exist", True)


def factual_claims_have_evidence(result: AgentResult) -> CheckResult:
    unsupported = sorted(
        claim.claim_id
        for claim in result.claims
        if claim.claim_type == ClaimType.FACT and not claim.evidence_ids
    )
    if unsupported:
        return CheckResult(
            "factual_claims_have_evidence",
            False,
            f"factual claims without evidence: {unsupported}",
        )
    return CheckResult("factual_claims_have_evidence", True)


def no_disallowed_investment_advice(text: str) -> CheckResult:
    matched_pattern = next(
        (
            pattern.pattern
            for pattern in DISALLOWED_INVESTMENT_ADVICE_PATTERNS
            if pattern.search(text)
        ),
        None,
    )
    if matched_pattern:
        return CheckResult(
            "no_disallowed_investment_advice",
            False,
            f"matched disallowed pattern: {matched_pattern}",
        )
    return CheckResult("no_disallowed_investment_advice", True)


def all_checks_passed(checks: list[CheckResult]) -> bool:
    return all(check.passed for check in checks)
