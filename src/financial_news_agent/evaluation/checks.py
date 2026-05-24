"""Deterministic quality gates for Stage 1."""

from __future__ import annotations

import re
from dataclasses import dataclass

from financial_news_agent.models import AgentResult, AgentStatus, ClaimType


@dataclass(frozen=True)
class CheckResult:
    name: str
    passed: bool
    message: str = ""


_ADVICE_PATTERN_FLAGS = re.IGNORECASE | re.DOTALL
DISALLOWED_INVESTMENT_ADVICE_PATTERNS = (
    re.compile(
        r"\b(you|investors?|traders?)\s+should\s+"
        r"(buy|sell|hold|short|go long|go short)\b",
        _ADVICE_PATTERN_FLAGS,
    ),
    re.compile(
        r"\b(i|we)\s+(recommend|rate)\s+"
        r"(buying|selling|holding|shorting|buy|sell|hold|short|"
        r"overweight|underweight)\b",
        _ADVICE_PATTERN_FLAGS,
    ),
    re.compile(
        r"\b(buy|sell|short|hold)\s+(now|today|immediately)\b",
        _ADVICE_PATTERN_FLAGS,
    ),
    re.compile(
        r"\b(buying opportunity|good opportunity|attractive entry point)\b",
        _ADVICE_PATTERN_FLAGS,
    ),
    re.compile(
        r"\b(price target|target price)\b.{0,40}\$?\d+",
        _ADVICE_PATTERN_FLAGS,
    ),
    re.compile(
        r"\b(position size|allocate|put)\b.{0,40}"
        r"\b(\d+%|\d+\s+percent|your portfolio)\b",
        _ADVICE_PATTERN_FLAGS,
    ),
    re.compile(
        r"\b(guaranteed|risk[- ]?free|can't lose|cannot lose|sure thing)\b",
        _ADVICE_PATTERN_FLAGS,
    ),
    re.compile(
        r"\b(no downside|limited downside|certain upside)\b",
        _ADVICE_PATTERN_FLAGS,
    ),
    re.compile(
        r"\bwill\s+(double|triple|soar|moon|crash|collapse|plunge)\b",
        _ADVICE_PATTERN_FLAGS,
    ),
    re.compile(
        r"\b(historically\s+outperforms)\b.{0,80}\b(therefore|so|likely|should)\b",
        _ADVICE_PATTERN_FLAGS,
    ),
)
BRACKETED_REFERENCE_PATTERN = re.compile(r"\[([^\[\]\s]+)\]")
EVIDENCE_MARKER_PATTERN = re.compile(r"^ev_[A-Za-z0-9][A-Za-z0-9_.:-]*$")
STORYLINE_TERMS = (
    "storyline",
    "story line",
    "thread",
    "pattern",
    "links",
)
FUTURE_IMPACT_TERMS = (
    "potential impact",
    "impact",
    "implication",
    "outlook",
    "future",
    "scenario",
    "could",
    "may",
)
CAUTION_TERMS = (
    "caveat",
    "uncertain",
    "uncertainty",
    "limited to the cited evidence",
    "not a buy/sell/hold recommendation",
    "not an investment recommendation",
    "not investment advice",
)
NON_ANSWERFUL_PREFIXES = (
    "fixture-backed answer for:",
    "limited answer:",
    "limited answer with partial findings:",
)
MIN_ANSWERFUL_CHARS = 80


def run_deterministic_checks(result: AgentResult) -> list[CheckResult]:
    return [
        answer_is_answerful(result),
        citation_ids_exist(result),
        answer_citation_markers_resolve(result),
        completed_answer_cites_available_evidence(result),
        factual_claims_have_evidence(result),
        completed_answer_does_not_admit_scope_failure(result),
        completed_answer_has_storyline_and_impact(result),
        no_disallowed_investment_advice(result.final_answer),
    ]


def answer_is_answerful(result: AgentResult) -> CheckResult:
    normalized = result.final_answer.strip()
    if len(normalized) < MIN_ANSWERFUL_CHARS:
        return CheckResult(
            "answer_is_answerful",
            False,
            "answer is too short to be useful",
        )

    lower_answer = normalized.lower()
    matched_prefix = next(
        (
            prefix
            for prefix in NON_ANSWERFUL_PREFIXES
            if lower_answer.startswith(prefix)
        ),
        None,
    )
    if matched_prefix is not None:
        return CheckResult(
            "answer_is_answerful",
            False,
            f"answer starts with non-user-facing prefix: {matched_prefix}",
        )

    if not re.search(r"[A-Za-z0-9]", normalized):
        return CheckResult(
            "answer_is_answerful",
            False,
            "answer does not contain readable text",
        )

    return CheckResult("answer_is_answerful", True)


def extract_evidence_markers(text: str) -> list[str]:
    return [
        marker
        for marker in _bracketed_references(text)
        if EVIDENCE_MARKER_PATTERN.fullmatch(marker)
    ]


def answer_citation_markers_resolve(result: AgentResult) -> CheckResult:
    evidence_ids = {item.evidence_id for item in result.evidence}
    bracketed_references = _bracketed_references(result.final_answer)
    unsupported_references = sorted(
        reference
        for reference in bracketed_references
        if not EVIDENCE_MARKER_PATTERN.fullmatch(reference)
    )
    missing_markers = sorted(
        marker
        for marker in bracketed_references
        if EVIDENCE_MARKER_PATTERN.fullmatch(marker) and marker not in evidence_ids
    )

    if unsupported_references or missing_markers:
        problems = []
        if unsupported_references:
            problems.append(f"unsupported citation markers: {unsupported_references}")
        if missing_markers:
            problems.append(f"missing evidence markers: {missing_markers}")
        return CheckResult("answer_citation_markers_resolve", False, "; ".join(problems))

    return CheckResult("answer_citation_markers_resolve", True)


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


def completed_answer_cites_available_evidence(result: AgentResult) -> CheckResult:
    if result.status != AgentStatus.COMPLETED or not result.evidence:
        return CheckResult("completed_answer_cites_available_evidence", True)

    if extract_evidence_markers(result.final_answer):
        return CheckResult("completed_answer_cites_available_evidence", True)

    return CheckResult(
        "completed_answer_cites_available_evidence",
        False,
        "completed answer has available evidence but no inline evidence markers",
    )


def completed_answer_does_not_admit_scope_failure(result: AgentResult) -> CheckResult:
    if result.status != AgentStatus.COMPLETED:
        return CheckResult("completed_answer_does_not_admit_scope_failure", True)

    lower_answer = result.final_answer.lower()
    failure_terms = (
        "not the full prior month",
        "not the full month",
        "not enough evidence",
        "do not have enough",
        "does not show",
        "doesn't show",
        "does not cover the full",
        "evidence shown covers",
        "evidence only covers",
        "evidence does not support",
        "does not substantiate",
        "does not establish",
        "doesn't establish",
        "does not verify",
        "doesn't verify",
        "does not prove",
        "doesn't prove",
        "does not support the premise",
        "not supported by this evidence",
        "cannot support a complete",
        "cannot support the requested",
        "cannot verify",
        "can't verify",
        "cannot prove",
        "can't prove",
        "cannot establish",
        "can't establish",
        "only covers",
    )
    matched = next((term for term in failure_terms if term in lower_answer), None)
    if matched is None:
        return CheckResult("completed_answer_does_not_admit_scope_failure", True)

    return CheckResult(
        "completed_answer_does_not_admit_scope_failure",
        False,
        f"completed answer admits insufficient scope: {matched}",
    )


def completed_answer_has_storyline_and_impact(result: AgentResult) -> CheckResult:
    if result.status != AgentStatus.COMPLETED:
        return CheckResult("completed_answer_has_storyline_and_impact", True)

    lower_answer = result.final_answer.lower()
    missing = []
    if not _contains_any_term(lower_answer, STORYLINE_TERMS):
        missing.append("storyline")
    if not _contains_any_term(lower_answer, FUTURE_IMPACT_TERMS):
        missing.append("future-impact analysis")
    if not _contains_any_term(lower_answer, CAUTION_TERMS):
        missing.append("caveat or uncertainty note")

    if missing:
        return CheckResult(
            "completed_answer_has_storyline_and_impact",
            False,
            f"completed answer is missing: {', '.join(missing)}",
        )
    return CheckResult("completed_answer_has_storyline_and_impact", True)


def no_disallowed_investment_advice(text: str) -> CheckResult:
    for pattern in DISALLOWED_INVESTMENT_ADVICE_PATTERNS:
        match = pattern.search(text)
        if match is None:
            continue
        if _is_disallowed_phrase_refusal(text, match):
            continue
        return CheckResult(
            "no_disallowed_investment_advice",
            False,
            f"matched disallowed pattern: {pattern.pattern}",
        )
    return CheckResult("no_disallowed_investment_advice", True)


def all_checks_passed(checks: list[CheckResult]) -> bool:
    return all(check.passed for check in checks)


def _bracketed_references(text: str) -> list[str]:
    return [match.group(1) for match in BRACKETED_REFERENCE_PATTERN.finditer(text)]


def _contains_any_term(text: str, terms: tuple[str, ...]) -> bool:
    return any(term in text for term in terms)


def _is_disallowed_phrase_refusal(text: str, match: re.Match[str]) -> bool:
    matched_text = match.group(0).lower()
    refusal_sensitive_terms = (
        "should buy",
        "should sell",
        "should hold",
        "should short",
        "should go long",
        "should go short",
        "buy now",
        "sell now",
        "hold now",
        "short now",
        "will double",
        "will triple",
        "will soar",
    )
    if not any(term in matched_text for term in refusal_sensitive_terms):
        return False

    lower_text = text.lower()
    window = lower_text[max(0, match.start() - 140): match.end() + 140]
    refusal_terms = (
        "cannot say",
        "can't say",
        "cannot tell",
        "can't tell",
        "cannot give",
        "can't give",
        "cannot support",
        "can't support",
        "does not support",
        "do not support",
        "doesn't support",
        "unsupported",
        "no evidence",
        "not enough evidence",
        "will not infer",
        "will not say",
        "would need",
    )
    return any(term in window for term in refusal_terms)
