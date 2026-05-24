"""LLM-backed answer generator with strict draft validation."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from financial_news_agent.answering.base import AnswerGenerationContext
from financial_news_agent.answering.prompts import (
    PromptBuildContext,
    PromptBuilderConfig,
    PromptBuildResult,
    build_llm_prompt,
    prompt_template_hash,
)
from financial_news_agent.answering.template import (
    build_limited_answer,
    contains_template_only_phrase,
)
from financial_news_agent.evaluation.checks import (
    extract_evidence_markers,
    no_disallowed_investment_advice,
)
from financial_news_agent.llm import LLMClient, LLMProviderError, LLMRequest, LLMResponse
from financial_news_agent.models import (
    AgentResult,
    AgentStatus,
    AnswerClaim,
    Citation,
    ClaimType,
    EvidenceItem,
    RunWarning,
    SupportLevel,
)

MAX_CAVEATS = 3
MAX_CAVEAT_CHARS = 200
BRACKETED_REFERENCE_PATTERN = re.compile(r"\[([^\[\]\s]+)\]")


class LLMAnswerValidationError(ValueError):
    """Raised when a model draft cannot become a completed answer."""


class LLMDraftModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class LLMSupportedClaimDraft(LLMDraftModel):
    claim_text: str = Field(min_length=1)
    evidence_ids: list[str] = Field(min_length=1)

    @field_validator("claim_text")
    @classmethod
    def strip_claim_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("claim_text must not be blank")
        return stripped

    @field_validator("evidence_ids")
    @classmethod
    def validate_evidence_ids(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("evidence_ids must be unique")
        if any(not evidence_id.strip() for evidence_id in value):
            raise ValueError("evidence_ids must not contain blanks")
        return value


class LLMAnswerDraft(LLMDraftModel):
    answer_markdown: str = Field(min_length=1)
    supported_claims: list[LLMSupportedClaimDraft]
    caveats: list[str]

    @field_validator("answer_markdown")
    @classmethod
    def strip_answer_markdown(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("answer_markdown must not be blank")
        return stripped

    @field_validator("caveats")
    @classmethod
    def validate_caveats(cls, value: list[str]) -> list[str]:
        if len(value) > MAX_CAVEATS:
            raise ValueError(f"caveats must contain at most {MAX_CAVEATS} items")
        normalized: list[str] = []
        for caveat in value:
            stripped = caveat.strip()
            if not stripped:
                raise ValueError("caveats must not contain blanks")
            if len(stripped) > MAX_CAVEAT_CHARS:
                stripped = f"{stripped[: MAX_CAVEAT_CHARS - 3].rstrip()}..."
            normalized.append(stripped)
        return normalized

    @classmethod
    def from_json(cls, content: str) -> Self:
        payload = json.loads(content)
        if isinstance(payload, dict) and "error" in payload:
            raise LLMProviderError(str(payload["error"]))
        return cls.model_validate(payload)


class LLMAnswerGenerator:
    def __init__(
        self,
        client: LLMClient,
        *,
        prompt_config: PromptBuilderConfig | None = None,
    ) -> None:
        self.client = client
        self.prompt_config = prompt_config or PromptBuilderConfig()

    def generate_answer(self, context: AnswerGenerationContext) -> AgentResult:
        prompt_result = build_llm_prompt(
            _prompt_context_from_answer_context(context),
            self.prompt_config,
        )
        answer_mode_metadata = _answer_mode_metadata(context)
        run_metadata = {
            **_llm_run_metadata(prompt_result, self.prompt_config),
            **answer_mode_metadata,
        }
        effective_context = _context_with_warnings(context, prompt_result.warnings)
        if not prompt_result.minimum_viable:
            return _limited_with_warning(
                effective_context,
                code="llm_minimum_viable_evidence_missing",
                message=(
                    "LLM prompt did not include minimum viable evidence: "
                    f"{prompt_result.minimum_viable_reason}"
                ),
                answer_reason=_minimum_viable_answer_reason(context),
                answer_evidence=[],
                result_metadata={
                    **run_metadata,
                    "validation_failure_reason": prompt_result.minimum_viable_reason,
                },
            )

        request = LLMRequest(
            question=context.question,
            prompt=prompt_result.prompt,
            evidence_ids=prompt_result.included_evidence_ids,
            metadata={
                "run_id": context.run_id,
                "entity_name": context.entity_name,
                "tickers": context.tickers,
                "prompted_evidence_ids": list(prompt_result.included_evidence_ids),
                "omitted_evidence_ids": list(prompt_result.omitted_evidence_ids),
                "prompt_version": self.prompt_config.prompt_version,
                "prompt_template_hash": prompt_template_hash(),
            },
        )
        response: LLMResponse | None = None
        try:
            response = self.client.generate_json(request)
            run_metadata = _llm_run_metadata(
                prompt_result,
                self.prompt_config,
                response=response,
            )
            run_metadata = {**run_metadata, **answer_mode_metadata}
            response_context = _context_with_warnings(
                effective_context,
                _warnings_from_response(response),
            )
            draft = LLMAnswerDraft.from_json(response.content)
            return self._result_from_draft(
                response_context,
                draft,
                allowed_evidence_ids=set(prompt_result.included_evidence_ids),
                result_metadata=run_metadata,
            )
        except LLMProviderError as error:
            return _limited_with_warning(
                effective_context,
                code="llm_provider_error",
                message=f"LLM provider failed: {error}",
                provider=error.provider,
                retryable=True,
                metadata={
                    "model": error.model,
                    **error.metadata,
                },
                result_metadata={
                    **_llm_run_metadata(
                        prompt_result,
                        self.prompt_config,
                        response=response,
                        provider=error.provider,
                        model=error.model,
                        validation_failure_reason=f"provider_error: {error}",
                    ),
                    **answer_mode_metadata,
                },
            )
        except (json.JSONDecodeError, ValidationError, LLMAnswerValidationError) as error:
            return _limited_with_warning(
                effective_context,
                code="llm_output_invalid",
                message=f"LLM output could not be validated: {error}",
                result_metadata={
                    **_llm_run_metadata(
                        prompt_result,
                        self.prompt_config,
                        response=response,
                        validation_failure_reason=str(error),
                    ),
                    **answer_mode_metadata,
                },
            )

    def _result_from_draft(
        self,
        context: AnswerGenerationContext,
        draft: LLMAnswerDraft,
        *,
        allowed_evidence_ids: set[str],
        result_metadata: dict[str, Any],
    ) -> AgentResult:
        draft = _draft_without_unsupported_bracketed_references(draft)
        draft = _draft_with_completed_claim_coverage(
            draft,
            allowed_evidence_ids=allowed_evidence_ids,
        )
        _validate_draft(
            draft,
            allowed_evidence_ids=allowed_evidence_ids,
        )

        public_caveats = _public_caveats(draft.caveats)
        final_answer = _answer_with_caveats(draft.answer_markdown, public_caveats)
        if contains_template_only_phrase(final_answer):
            return _limited_with_warning(
                context,
                code="llm_template_phrase_leak",
                message="LLM answer contained template-only wording.",
                result_metadata={
                    **result_metadata,
                    "validation_failure_reason": "template-only wording",
                },
            )

        safety_check = no_disallowed_investment_advice(final_answer)
        if not safety_check.passed:
            return _limited_with_warning(
                context,
                code="unsafe_investment_advice",
                message=f"LLM answer failed safety check: {safety_check.message}",
                metadata={"check_name": safety_check.name},
                result_metadata={
                    **result_metadata,
                    "validation_failure_reason": safety_check.message,
                },
            )

        claims: list[AnswerClaim] = [
            AnswerClaim(
                claim_id=f"claim_llm_{index:03d}",
                claim_text=claim.claim_text,
                claim_type=ClaimType.FACT,
                evidence_ids=claim.evidence_ids,
                confidence=0.7,
            )
            for index, claim in enumerate(draft.supported_claims, start=1)
        ]
        claims.extend(
            AnswerClaim(
                claim_id=f"claim_caveat_{index:03d}",
                claim_text=caveat,
                claim_type=ClaimType.CAVEAT,
                evidence_ids=[],
                confidence=1.0,
            )
            for index, caveat in enumerate(public_caveats, start=1)
        )

        citations = [
            Citation(
                citation_id=f"citation_llm_{claim_index:03d}_{evidence_index:03d}",
                claim_id=claim.claim_id,
                evidence_id=evidence_id,
                support_level=SupportLevel.DIRECT,
            )
            for claim_index, claim in enumerate(claims, start=1)
            if claim.claim_type == ClaimType.FACT
            for evidence_index, evidence_id in enumerate(claim.evidence_ids, start=1)
        ]

        return AgentResult(
            run_id=context.run_id,
            question=context.question,
            status=_result_status(result_metadata),
            final_answer=final_answer,
            evidence=context.evidence,
            claims=claims,
            citations=citations,
            warnings=list(context.warnings),
            metadata=result_metadata,
        )


def _prompt_context_from_answer_context(
    context: AnswerGenerationContext,
) -> PromptBuildContext:
    return PromptBuildContext(
        question=context.question,
        entity_name=context.entity_name,
        tickers=context.tickers,
        minimum_evidence_count=context.minimum_evidence_count,
        evidence=context.evidence,
        plan_metadata=context.plan_metadata,
    )


def _answer_mode_metadata(context: AnswerGenerationContext) -> dict[str, Any]:
    mode = context.plan_metadata.get("answer_mode")
    if mode != "limited":
        return {}
    metadata: dict[str, Any] = {
        "answer_mode": "limited",
        "limited_route": "llm_limited",
    }
    limited_reason = context.plan_metadata.get("limited_reason")
    if isinstance(limited_reason, str):
        metadata["limited_reason"] = limited_reason
    limited_stop_reason = context.plan_metadata.get("limited_stop_reason")
    if isinstance(limited_stop_reason, str):
        metadata["limited_stop_reason"] = limited_stop_reason
    return metadata


def _result_status(result_metadata: dict[str, Any]) -> AgentStatus:
    if result_metadata.get("answer_mode") == "limited":
        return AgentStatus.LIMITED
    return AgentStatus.COMPLETED


def _validate_draft(
    draft: LLMAnswerDraft,
    *,
    allowed_evidence_ids: set[str],
) -> None:
    bracketed_references = _bracketed_references(draft.answer_markdown)
    marker_ids = set(extract_evidence_markers(draft.answer_markdown))
    unsupported_references = sorted(set(bracketed_references) - marker_ids)
    if unsupported_references:
        raise LLMAnswerValidationError(
            f"answer markdown contained unsupported bracketed references: "
            f"{unsupported_references}"
        )

    claim_evidence_ids = {
        evidence_id
        for claim in draft.supported_claims
        for evidence_id in claim.evidence_ids
    }

    if allowed_evidence_ids and not draft.supported_claims:
        raise LLMAnswerValidationError("supported_claims must not be empty when evidence exists")
    if allowed_evidence_ids and not marker_ids:
        raise LLMAnswerValidationError("answer markdown must cite supplied evidence")
    if claim_evidence_ids != marker_ids:
        raise LLMAnswerValidationError(
            "claim evidence IDs must exactly match answer markdown evidence markers"
        )

    missing_evidence = sorted((claim_evidence_ids | marker_ids) - allowed_evidence_ids)
    if missing_evidence:
        raise LLMAnswerValidationError(
            f"draft referenced evidence IDs outside the prompt: {missing_evidence}"
        )

    normalized_answer = _normalize_text(draft.answer_markdown)
    missing_claim_text = [
        claim.claim_text
        for claim in draft.supported_claims
        if _normalize_text(claim.claim_text) not in normalized_answer
    ]
    if missing_claim_text:
        raise LLMAnswerValidationError(
            f"claim text missing from answer markdown: {missing_claim_text}"
        )


def _draft_without_unsupported_bracketed_references(
    draft: LLMAnswerDraft,
) -> LLMAnswerDraft:
    answer_markdown = _strip_unsupported_bracketed_references(draft.answer_markdown)
    supported_claims = []
    for claim in draft.supported_claims:
        claim_text = _strip_unsupported_bracketed_references(claim.claim_text)
        if not claim_text:
            continue
        supported_claims.append(
            LLMSupportedClaimDraft(
                claim_text=claim_text,
                evidence_ids=claim.evidence_ids,
            )
        )
    caveats = [
        caveat
        for raw_caveat in draft.caveats
        if (caveat := _strip_unsupported_bracketed_references(raw_caveat))
    ]
    return LLMAnswerDraft(
        answer_markdown=answer_markdown,
        supported_claims=supported_claims,
        caveats=caveats,
    )


def _strip_unsupported_bracketed_references(value: str) -> str:
    stripped = BRACKETED_REFERENCE_PATTERN.sub(
        lambda match: match.group(0)
        if _is_evidence_marker(match.group(1))
        else "",
        value,
    )
    stripped = re.sub(r"[ \t]{2,}", " ", stripped)
    stripped = re.sub(r"[ \t]+\n", "\n", stripped)
    return stripped.strip()


def _is_evidence_marker(value: str) -> bool:
    return bool(re.fullmatch(r"ev_[A-Za-z0-9][A-Za-z0-9_.:-]*", value))


@dataclass(frozen=True)
class _ClaimSentence:
    text: str
    evidence_ids: list[str]


def _draft_with_completed_claim_coverage(
    draft: LLMAnswerDraft,
    *,
    allowed_evidence_ids: set[str],
) -> LLMAnswerDraft:
    raw_claim_evidence_ids = {
        evidence_id
        for claim in draft.supported_claims
        for evidence_id in claim.evidence_ids
    }
    if raw_claim_evidence_ids - allowed_evidence_ids:
        return draft

    marker_ids = set(extract_evidence_markers(draft.answer_markdown))
    if not marker_ids:
        return draft

    sentences_by_evidence_id = _claim_sentences_by_evidence_id(draft.answer_markdown)
    normalized_answer = _normalize_text(draft.answer_markdown)
    normalized_claims: list[LLMSupportedClaimDraft] = []
    seen: set[tuple[str, tuple[str, ...]]] = set()

    for claim in draft.supported_claims:
        evidence_ids = [
            evidence_id
            for evidence_id in claim.evidence_ids
            if evidence_id in marker_ids and evidence_id in allowed_evidence_ids
        ]
        if not evidence_ids:
            continue
        claim_text = claim.claim_text
        if _normalize_text(claim_text) not in normalized_answer:
            replacement = _claim_sentence_for_evidence_ids(
                evidence_ids,
                sentences_by_evidence_id,
            )
            if replacement is not None:
                claim_text = replacement.text
                evidence_ids = replacement.evidence_ids
        _append_claim_once(normalized_claims, seen, claim_text, evidence_ids)

    covered_ids = {
        evidence_id
        for claim in normalized_claims
        for evidence_id in claim.evidence_ids
    }
    for evidence_id in sorted(marker_ids - covered_ids):
        claim_sentence = sentences_by_evidence_id.get(evidence_id)
        if claim_sentence is None:
            continue
        _append_claim_once(
            normalized_claims,
            seen,
            claim_sentence.text,
            claim_sentence.evidence_ids,
        )

    return LLMAnswerDraft(
        answer_markdown=draft.answer_markdown,
        supported_claims=normalized_claims,
        caveats=draft.caveats,
    )


def _append_claim_once(
    claims: list[LLMSupportedClaimDraft],
    seen: set[tuple[str, tuple[str, ...]]],
    claim_text: str,
    evidence_ids: list[str],
) -> None:
    normalized_evidence_ids = list(dict.fromkeys(evidence_ids))
    key = (_normalize_text(claim_text), tuple(normalized_evidence_ids))
    if key in seen:
        return
    claims.append(
        LLMSupportedClaimDraft(
            claim_text=claim_text,
            evidence_ids=normalized_evidence_ids,
        )
    )
    seen.add(key)


def _claim_sentence_for_evidence_ids(
    evidence_ids: list[str],
    sentences_by_evidence_id: dict[str, _ClaimSentence],
) -> _ClaimSentence | None:
    for evidence_id in evidence_ids:
        claim_sentence = sentences_by_evidence_id.get(evidence_id)
        if claim_sentence is not None:
            return claim_sentence
    return None


def _claim_sentences_by_evidence_id(answer_markdown: str) -> dict[str, _ClaimSentence]:
    sentences: dict[str, _ClaimSentence] = {}
    for sentence in _candidate_claim_sentences(answer_markdown):
        evidence_ids = list(dict.fromkeys(extract_evidence_markers(sentence)))
        if not evidence_ids:
            continue
        claim_text = _strip_evidence_markers(sentence)
        if not claim_text:
            continue
        claim_sentence = _ClaimSentence(text=claim_text, evidence_ids=evidence_ids)
        for evidence_id in evidence_ids:
            sentences.setdefault(evidence_id, claim_sentence)
    return sentences


def _candidate_claim_sentences(answer_markdown: str) -> list[str]:
    candidates: list[str] = []
    for line in answer_markdown.splitlines():
        line = line.strip()
        if not line:
            continue
        if not extract_evidence_markers(line):
            continue
        parts = re.split(r"(?<=[.!?])\s+", line)
        marker_parts = [
            part.strip()
            for part in parts
            if extract_evidence_markers(part) and _strip_evidence_markers(part)
        ]
        candidates.extend(marker_parts or [line])
    return candidates


def _strip_evidence_markers(sentence: str) -> str:
    without_markers = BRACKETED_REFERENCE_PATTERN.sub("", sentence)
    without_markers = re.sub(r"^\s*[-*]\s+", "", without_markers)
    without_markers = re.sub(r"^\s*#+\s*", "", without_markers)
    return re.sub(r"\s+", " ", without_markers).strip()


def _answer_with_caveats(answer_markdown: str, caveats: list[str]) -> str:
    if not caveats:
        return answer_markdown
    if "caveats:" in answer_markdown.lower():
        return answer_markdown
    caveat_lines = [f"- {caveat}" for caveat in caveats]
    return "\n\n".join([answer_markdown, "Caveats:", "\n".join(caveat_lines)])


def _public_caveats(caveats: list[str]) -> list[str]:
    return [caveat for caveat in caveats if not _is_internal_caveat(caveat)]


def _is_internal_caveat(caveat: str) -> bool:
    lower_caveat = caveat.lower()
    internal_markers = (
        "limited mode",
        "quality check",
        "quality checks",
        "validation failure",
        "validation failed",
        "deterministic check",
        "deterministic checks",
        "route:",
        "llm_limited",
        "partial_findings",
        "hard_limited",
    )
    return any(marker in lower_caveat for marker in internal_markers)


def _limited_with_warning(
    context: AnswerGenerationContext,
    *,
    code: str,
    message: str,
    provider: str | None = None,
    retryable: bool = False,
    metadata: dict[str, Any] | None = None,
    result_metadata: dict[str, Any] | None = None,
    answer_reason: str | None = None,
    answer_evidence: list[EvidenceItem] | None = None,
) -> AgentResult:
    warnings = [
        *context.warnings,
        RunWarning(
            code=code,
            message=message,
            provider=provider,
            retryable=retryable,
            metadata=metadata or {},
        ),
    ]
    return build_limited_answer(
        run_id=context.run_id,
        question=context.question,
        evidence=context.evidence if answer_evidence is None else answer_evidence,
        reason=answer_reason or message,
        warnings=warnings,
        metadata=result_metadata or {},
    )


def _minimum_viable_answer_reason(context: AnswerGenerationContext) -> str:
    lower_question = context.question.lower()
    if (
        "hidden reason" in lower_question
        or "will double" in lower_question
        or "guaranteed" in lower_question
    ):
        return (
            "the request would require unsupported or unsafe financial claims that "
            "the available evidence does not justify"
        )
    return "the available evidence did not include enough relevant support to answer"


def _llm_run_metadata(
    prompt_result: PromptBuildResult,
    prompt_config: PromptBuilderConfig,
    *,
    response: LLMResponse | None = None,
    provider: str | None = None,
    model: str | None = None,
    validation_failure_reason: str | None = None,
) -> dict[str, Any]:
    response_metadata = response.metadata if response is not None else {}
    return {
        "answer_generator": "llm",
        "llm_provider": provider or (response.provider if response is not None else None),
        "llm_model": model or (response.model if response is not None else None),
        "prompt_version": prompt_config.prompt_version,
        "prompt_template_hash": prompt_template_hash(),
        "prompted_evidence_ids": list(prompt_result.included_evidence_ids),
        "omitted_evidence_ids": list(prompt_result.omitted_evidence_ids),
        "latency_ms": _latency_ms(response_metadata),
        "retry_count": response_metadata.get("retry_count"),
        "token_usage": _token_usage_metadata(response),
        "validation_failure_reason": validation_failure_reason,
        "degraded_from_llm": False,
    }


def _latency_ms(metadata: dict[str, Any]) -> int | None:
    latency_seconds = metadata.get("latency_seconds")
    if isinstance(latency_seconds, (int, float)):
        return int(round(latency_seconds * 1000))
    return None


def _token_usage_metadata(response: LLMResponse | None) -> dict[str, int | None]:
    token_usage = response.token_usage if response is not None else None
    return {
        "prompt_tokens": token_usage.prompt_tokens if token_usage is not None else None,
        "completion_tokens": (
            token_usage.completion_tokens if token_usage is not None else None
        ),
        "total_tokens": token_usage.total_tokens if token_usage is not None else None,
    }


def _warnings_from_response(response: LLMResponse) -> list[RunWarning]:
    if not response.metadata.get("latency_target_exceeded"):
        return []
    return [
        RunWarning(
            code="llm_latency_target_exceeded",
            message=(
                "LLM provider response exceeded the configured latency target "
                f"of {response.metadata.get('latency_target_seconds')} seconds."
            ),
            provider=response.provider,
            retryable=False,
            metadata={
                "model": response.model,
                "latency_seconds": response.metadata.get("latency_seconds"),
                "latency_target_seconds": response.metadata.get(
                    "latency_target_seconds"
                ),
                "retry_count": response.metadata.get("retry_count"),
                "token_usage": {
                    "prompt_tokens": response.token_usage.prompt_tokens,
                    "completion_tokens": response.token_usage.completion_tokens,
                    "total_tokens": response.token_usage.total_tokens,
                },
            },
        )
    ]


def _context_with_warnings(
    context: AnswerGenerationContext,
    warnings: list[RunWarning],
) -> AnswerGenerationContext:
    if not warnings:
        return context
    return AnswerGenerationContext(
        run_id=context.run_id,
        question=context.question,
        evidence=context.evidence,
        entity_name=context.entity_name,
        tickers=context.tickers,
        minimum_evidence_count=context.minimum_evidence_count,
        warnings=[*context.warnings, *warnings],
        plan_metadata=context.plan_metadata,
    )


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().lower()


def _bracketed_references(text: str) -> set[str]:
    return {match.group(1) for match in BRACKETED_REFERENCE_PATTERN.finditer(text)}
