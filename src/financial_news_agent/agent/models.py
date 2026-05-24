"""Minimal agent state, action, observation, and stop-reason contracts."""

from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum
from typing import Any, Self

from pydantic import Field, field_validator, model_validator

from financial_news_agent.models import AgentStatus, TraceableModel


class AgentActionType(StrEnum):
    CREATE_PLAN = "create_plan"
    SEARCH_NEWS = "search_news"
    FETCH_MARKET_DATA = "fetch_market_data"
    OBSERVE_EVIDENCE = "observe_evidence"
    EVALUATE_EVIDENCE = "evaluate_evidence"
    GENERATE_ANSWER = "generate_answer"
    EVALUATE_ANSWER = "evaluate_answer"
    REPAIR_ANSWER = "repair_answer"
    SEARCH_MORE = "search_more"
    RETURN_LIMITED = "return_limited"
    STOP_COMPLETED = "stop_completed"


class StopReason(StrEnum):
    COMPLETED = "completed"
    PLANNING_FAILED = "planning_failed"
    INSUFFICIENT_EVIDENCE = "insufficient_evidence"
    INVESTMENT_ADVICE_GUARD = "investment_advice_guard"
    QUALITY_CHECK_FAILED = "quality_check_failed"
    MAX_STEPS_EXCEEDED = "max_steps_exceeded"
    EVALUATION_LIMITED = "evaluation_limited"


class ResearchDecisionAction(StrEnum):
    SEARCH_MORE = "search_more"
    GENERATE_ANSWER = "generate_answer"
    RETURN_LIMITED = "return_limited"
    REPAIR_ANSWER = "repair_answer"
    STOP_COMPLETED = "stop_completed"


class AnswerMode(StrEnum):
    COMPLETED = "completed"
    PARTIAL = "partial"
    LIMITED = "limited"


class ResearchDecision(TraceableModel):
    action: ResearchDecisionAction
    answer_mode: AnswerMode
    rationale: str = Field(min_length=1)
    evidence_gap_reason: str | None = None
    follow_up_queries: list[str] = Field(default_factory=list)
    representative_entities: list[str] = Field(default_factory=list)
    representative_tickers: list[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("rationale")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("value must not be blank")
        return stripped

    @field_validator("evidence_gap_reason")
    @classmethod
    def strip_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped or None

    @field_validator("follow_up_queries", "representative_entities")
    @classmethod
    def require_unique_nonblank_values(cls, value: list[str]) -> list[str]:
        normalized = [item.strip() for item in value if item.strip()]
        if len(set(normalized)) != len(normalized):
            raise ValueError("values must be unique")
        return normalized

    @field_validator("representative_tickers")
    @classmethod
    def normalize_unique_tickers(cls, value: list[str]) -> list[str]:
        normalized = [ticker.strip().upper() for ticker in value if ticker.strip()]
        if len(set(normalized)) != len(normalized):
            raise ValueError("tickers must be unique")
        return normalized


class AgentAction(TraceableModel):
    action_id: str = Field(min_length=1)
    action_type: AgentActionType
    reason: str = Field(min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("action_id", "reason")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("value must not be blank")
        return stripped


class AgentObservation(TraceableModel):
    observation_id: str = Field(min_length=1)
    action_id: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    evidence_ids: list[str] = Field(default_factory=list)
    warning_codes: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @field_validator("observation_id", "action_id", "summary")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("value must not be blank")
        return stripped

    @field_validator("evidence_ids", "warning_codes")
    @classmethod
    def require_unique_nonblank_values(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("values must be unique")
        if any(not item.strip() for item in value):
            raise ValueError("values must not contain blanks")
        return value


class AgentTrace(TraceableModel):
    actions: list[AgentAction] = Field(default_factory=list)
    observations: list[AgentObservation] = Field(default_factory=list)
    stop_reason: StopReason | None = None
    repair_count: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def observations_reference_actions(self) -> Self:
        action_ids = {action.action_id for action in self.actions}
        missing = sorted(
            observation.action_id
            for observation in self.observations
            if observation.action_id not in action_ids
        )
        if missing:
            raise ValueError(f"observations reference missing actions: {missing}")
        return self


class ResearchState(TraceableModel):
    run_id: str = Field(min_length=1)
    question: str = Field(min_length=1)
    plan: dict[str, Any] | None = None
    action_trace: AgentTrace = Field(default_factory=AgentTrace)
    evidence_ids: list[str] = Field(default_factory=list)
    warning_codes: list[str] = Field(default_factory=list)
    answer_status: AgentStatus | None = None
    answer_draft: str | None = None
    evaluation_result: dict[str, Any] | None = None
    repair_count: int = Field(default=0, ge=0)
    stop_reason: StopReason | None = None

    @field_validator("run_id", "question")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("value must not be blank")
        return stripped

    @field_validator("evidence_ids", "warning_codes")
    @classmethod
    def require_unique_nonblank_values(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("values must be unique")
        if any(not item.strip() for item in value):
            raise ValueError("values must not contain blanks")
        return value
