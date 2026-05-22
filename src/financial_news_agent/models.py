"""Core traceability models for the financial news agent."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class SourceType(StrEnum):
    NEWS = "news"
    MARKET_DATA = "market_data"
    KMS = "kms"


class ClaimType(StrEnum):
    FACT = "fact"
    INFERENCE = "inference"
    FORECAST = "forecast"
    CAVEAT = "caveat"


class SupportLevel(StrEnum):
    DIRECT = "direct"
    INDIRECT = "indirect"
    BACKGROUND = "background"
    WEAK = "weak"


class AgentStatus(StrEnum):
    COMPLETED = "completed"
    LIMITED = "limited"
    FAILED = "failed"


def stable_payload_hash(payload: dict[str, Any]) -> str:
    """Return a deterministic hash for provider payload audit links."""

    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _aware_datetime(value: datetime | None) -> datetime | None:
    if value is None or value.tzinfo is not None:
        return value
    return value.replace(tzinfo=UTC)


class TraceableModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RunWarning(TraceableModel):
    code: str = Field(min_length=1)
    message: str = Field(min_length=1)
    provider: str | None = None
    retryable: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("code", "message")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("value must not be blank")
        return stripped


class SourceItem(TraceableModel):
    source_id: str = Field(min_length=1)
    source_type: SourceType = SourceType.NEWS
    provider: str = Field(min_length=1)
    title: str = Field(min_length=1)
    url: str | None = None
    published_at: datetime | None = None
    retrieved_at: datetime
    excerpt: str = Field(min_length=1)
    raw_payload: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("source_id", "provider", "title", "excerpt")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("value must not be blank")
        return stripped

    @field_validator("published_at", "retrieved_at")
    @classmethod
    def require_timezone(cls, value: datetime | None) -> datetime | None:
        return _aware_datetime(value)


class EvidenceItem(TraceableModel):
    evidence_id: str = Field(min_length=1)
    run_id: str = Field(min_length=1)
    source_type: SourceType
    provider: str = Field(min_length=1)
    title: str | None = None
    url_or_uri: str | None = None
    published_at: datetime | None = None
    retrieved_at: datetime
    excerpt: str = Field(min_length=1)
    raw_payload_hash: str = Field(min_length=32)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def from_source(
        cls,
        source: SourceItem,
        *,
        run_id: str,
        evidence_id: str | None = None,
    ) -> Self:
        return cls(
            evidence_id=evidence_id or f"ev_{source.source_id}",
            run_id=run_id,
            source_type=source.source_type,
            provider=source.provider,
            title=source.title,
            url_or_uri=source.url,
            published_at=source.published_at,
            retrieved_at=source.retrieved_at,
            excerpt=source.excerpt,
            raw_payload_hash=stable_payload_hash(source.raw_payload),
            metadata=source.metadata,
        )

    @field_validator("evidence_id", "run_id", "provider", "excerpt", "raw_payload_hash")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("value must not be blank")
        return stripped

    @field_validator("published_at", "retrieved_at")
    @classmethod
    def require_timezone(cls, value: datetime | None) -> datetime | None:
        return _aware_datetime(value)


class AnswerClaim(TraceableModel):
    claim_id: str = Field(min_length=1)
    claim_text: str = Field(min_length=1)
    claim_type: ClaimType
    evidence_ids: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)

    @field_validator("claim_id", "claim_text")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("value must not be blank")
        return stripped

    @field_validator("evidence_ids")
    @classmethod
    def require_unique_evidence_ids(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("evidence_ids must be unique")
        if any(not evidence_id.strip() for evidence_id in value):
            raise ValueError("evidence_ids must not contain blanks")
        return value

    @model_validator(mode="after")
    def require_fact_evidence(self) -> Self:
        if self.claim_type == ClaimType.FACT and not self.evidence_ids:
            raise ValueError("factual claims require at least one evidence_id")
        return self


class Citation(TraceableModel):
    citation_id: str = Field(min_length=1)
    claim_id: str = Field(min_length=1)
    evidence_id: str = Field(min_length=1)
    support_level: SupportLevel

    @field_validator("citation_id", "claim_id", "evidence_id")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("value must not be blank")
        return stripped


class AgentResult(TraceableModel):
    run_id: str = Field(min_length=1)
    question: str = Field(min_length=1)
    status: AgentStatus
    final_answer: str = Field(min_length=1)
    evidence: list[EvidenceItem] = Field(default_factory=list)
    claims: list[AnswerClaim] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    warnings: list[RunWarning] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    completed_at: datetime | None = None

    @field_validator("created_at", "completed_at")
    @classmethod
    def require_timezone(cls, value: datetime | None) -> datetime | None:
        return _aware_datetime(value)

    @model_validator(mode="after")
    def validate_traceability(self) -> Self:
        evidence_ids = {item.evidence_id for item in self.evidence}
        claim_ids = {claim.claim_id for claim in self.claims}
        cited_claim_ids = {citation.claim_id for citation in self.citations}

        for claim in self.claims:
            missing_evidence = set(claim.evidence_ids) - evidence_ids
            if missing_evidence:
                raise ValueError(
                    f"claim {claim.claim_id} references missing evidence: "
                    f"{sorted(missing_evidence)}"
                )
            if claim.claim_type == ClaimType.FACT and claim.claim_id not in cited_claim_ids:
                raise ValueError(f"factual claim {claim.claim_id} requires a citation")

        for citation in self.citations:
            if citation.claim_id not in claim_ids:
                raise ValueError(f"citation {citation.citation_id} references missing claim")
            if citation.evidence_id not in evidence_ids:
                raise ValueError(f"citation {citation.citation_id} references missing evidence")

        return self
