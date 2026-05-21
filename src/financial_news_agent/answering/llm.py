"""LLM-backed answer generator with strict draft validation."""

from __future__ import annotations

import json
import re
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

from financial_news_agent.answering.base import AnswerGenerationContext
from financial_news_agent.answering.template import (
    build_limited_answer,
    contains_template_only_phrase,
)
from financial_news_agent.evaluation.checks import extract_evidence_markers
from financial_news_agent.llm import LLMClient, LLMProviderError, LLMRequest
from financial_news_agent.models import (
    AgentResult,
    AgentStatus,
    AnswerClaim,
    Citation,
    ClaimType,
    RunWarning,
    SupportLevel,
)

DEFAULT_MAX_ANSWER_CHARS = 2400
MAX_CAVEATS = 3
MAX_CAVEAT_CHARS = 200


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
    supported_claims: list[LLMSupportedClaimDraft] = Field(min_length=1)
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
                raise ValueError(
                    f"caveats must be at most {MAX_CAVEAT_CHARS} characters"
                )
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
        max_answer_chars: int = DEFAULT_MAX_ANSWER_CHARS,
    ) -> None:
        self.client = client
        self.max_answer_chars = max_answer_chars

    def generate_answer(self, context: AnswerGenerationContext) -> AgentResult:
        request = _request_from_context(context, max_answer_chars=self.max_answer_chars)
        try:
            response = self.client.generate_json(request)
            draft = LLMAnswerDraft.from_json(response.content)
            return self._result_from_draft(context, draft)
        except LLMProviderError as error:
            return _limited_with_warning(
                context,
                code="llm_provider_error",
                message=f"LLM provider failed: {error}",
            )
        except (json.JSONDecodeError, ValidationError, LLMAnswerValidationError) as error:
            return _limited_with_warning(
                context,
                code="llm_output_invalid",
                message=f"LLM output could not be validated: {error}",
            )

    def _result_from_draft(
        self,
        context: AnswerGenerationContext,
        draft: LLMAnswerDraft,
    ) -> AgentResult:
        _validate_draft(context, draft, max_answer_chars=self.max_answer_chars)

        final_answer = _answer_with_caveats(draft)
        if len(final_answer) > self.max_answer_chars:
            raise LLMAnswerValidationError(
                f"answer_markdown exceeds {self.max_answer_chars} characters after caveats"
            )
        if contains_template_only_phrase(final_answer):
            return _limited_with_warning(
                context,
                code="llm_template_phrase_leak",
                message="LLM answer contained template-only wording.",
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
            for index, caveat in enumerate(draft.caveats, start=1)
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
            status=AgentStatus.COMPLETED,
            final_answer=final_answer,
            evidence=context.evidence,
            claims=claims,
            citations=citations,
            warnings=list(context.warnings),
        )


def _request_from_context(
    context: AnswerGenerationContext,
    *,
    max_answer_chars: int,
) -> LLMRequest:
    evidence_ids = tuple(item.evidence_id for item in context.evidence)
    prompt = "\n".join(
        [
            f"Question: {context.question}",
            "Evidence IDs:",
            *[f"- {evidence_id}" for evidence_id in evidence_ids],
            "Return JSON with answer_markdown, supported_claims, and caveats.",
        ]
    )
    return LLMRequest(
        question=context.question,
        prompt=prompt,
        evidence_ids=evidence_ids,
        max_answer_chars=max_answer_chars,
        metadata={
            "run_id": context.run_id,
            "entity_name": context.entity_name,
            "tickers": context.tickers,
        },
    )


def _validate_draft(
    context: AnswerGenerationContext,
    draft: LLMAnswerDraft,
    *,
    max_answer_chars: int,
) -> None:
    if len(draft.answer_markdown) > max_answer_chars:
        raise LLMAnswerValidationError(
            f"answer_markdown exceeds {max_answer_chars} characters"
        )

    evidence_ids = {item.evidence_id for item in context.evidence}
    marker_ids = set(extract_evidence_markers(draft.answer_markdown))
    claim_evidence_ids = {
        evidence_id
        for claim in draft.supported_claims
        for evidence_id in claim.evidence_ids
    }

    if not draft.supported_claims:
        raise LLMAnswerValidationError("supported_claims must not be empty")
    if claim_evidence_ids != marker_ids:
        raise LLMAnswerValidationError(
            "claim evidence IDs must exactly match answer markdown evidence markers"
        )

    missing_evidence = sorted((claim_evidence_ids | marker_ids) - evidence_ids)
    if missing_evidence:
        raise LLMAnswerValidationError(
            f"draft referenced missing evidence IDs: {missing_evidence}"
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


def _answer_with_caveats(draft: LLMAnswerDraft) -> str:
    if not draft.caveats:
        return draft.answer_markdown
    if "caveats:" in draft.answer_markdown.lower():
        return draft.answer_markdown
    caveat_lines = [f"- {caveat}" for caveat in draft.caveats]
    return "\n\n".join([draft.answer_markdown, "Caveats:", "\n".join(caveat_lines)])


def _limited_with_warning(
    context: AnswerGenerationContext,
    *,
    code: str,
    message: str,
) -> AgentResult:
    warnings = [
        *context.warnings,
        RunWarning(code=code, message=message, retryable=False),
    ]
    return build_limited_answer(
        run_id=context.run_id,
        question=context.question,
        evidence=context.evidence,
        reason=message,
        warnings=warnings,
    )


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().lower()
