"""Answer-generator routing for repeated LLM provider failures."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from financial_news_agent.answering.base import AnswerGenerationContext, AnswerGenerator
from financial_news_agent.answering.template import TemplateAnswerGenerator
from financial_news_agent.models import AgentResult, RunWarning

PROVIDER_FAILURE_WARNING_CODES = {"llm_provider_error"}
DEGRADED_WARNING_CODE = "llm_degraded_to_template"


@dataclass
class ProviderFailureState:
    consecutive_failures: int = 0
    degraded_until: datetime | None = None

    def is_degraded(self, now: datetime) -> bool:
        return self.degraded_until is not None and now < self.degraded_until

    def record_success(self) -> None:
        self.consecutive_failures = 0
        self.degraded_until = None

    def record_failure(
        self,
        *,
        now: datetime,
        threshold: int,
        cooldown_seconds: float,
    ) -> None:
        self.consecutive_failures += 1
        if self.consecutive_failures >= threshold:
            self.degraded_until = now + timedelta(seconds=cooldown_seconds)


class DegradingAnswerGenerator:
    """Route to a fallback generator while the live LLM provider is degraded."""

    def __init__(
        self,
        primary: AnswerGenerator,
        *,
        fallback: AnswerGenerator | None = None,
        failure_threshold: int = 3,
        cooldown_seconds: float = 3600,
        state: ProviderFailureState | None = None,
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ) -> None:
        self.primary = primary
        self.fallback = fallback or TemplateAnswerGenerator()
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self.state = state or ProviderFailureState()
        self.clock = clock

    def generate_answer(self, context: AnswerGenerationContext) -> AgentResult:
        now = self.clock()
        if self.state.is_degraded(now):
            return _with_degradation_metadata(
                self.fallback.generate_answer(
                    _context_with_warning(
                        context,
                        _degraded_warning(self.state, skipped_live_call=True),
                    )
                )
            )

        result = self.primary.generate_answer(context)
        if _has_provider_failure(result):
            self.state.record_failure(
                now=now,
                threshold=self.failure_threshold,
                cooldown_seconds=self.cooldown_seconds,
            )
            if self.state.is_degraded(now):
                return _with_degradation_metadata(
                    self.fallback.generate_answer(
                        _context_with_warning(
                            _context_replacing_warnings(context, result.warnings),
                            _degraded_warning(self.state, skipped_live_call=False),
                        )
                    )
                )
            return result

        self.state.record_success()
        return result


def _with_degradation_metadata(result: AgentResult) -> AgentResult:
    return result.model_copy(
        update={
            "metadata": {
                **result.metadata,
                "answer_generator": result.metadata.get("answer_generator", "template"),
                "degraded_from_llm": True,
            }
        }
    )


def _has_provider_failure(result: AgentResult) -> bool:
    return any(warning.code in PROVIDER_FAILURE_WARNING_CODES for warning in result.warnings)


def _degraded_warning(
    state: ProviderFailureState,
    *,
    skipped_live_call: bool,
) -> RunWarning:
    return RunWarning(
        code=DEGRADED_WARNING_CODE,
        message="LLM provider is in cooldown; template answer generator was used.",
        retryable=True,
        metadata={
            "consecutive_failures": state.consecutive_failures,
            "degraded_until": (
                state.degraded_until.isoformat() if state.degraded_until else None
            ),
            "skipped_live_call": skipped_live_call,
        },
    )


def _context_with_warning(
    context: AnswerGenerationContext,
    warning: RunWarning,
) -> AnswerGenerationContext:
    return _context_with_warnings(context, [warning])


def _context_with_warnings(
    context: AnswerGenerationContext,
    warnings: list[RunWarning],
) -> AnswerGenerationContext:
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


def _context_replacing_warnings(
    context: AnswerGenerationContext,
    warnings: list[RunWarning],
) -> AnswerGenerationContext:
    return AnswerGenerationContext(
        run_id=context.run_id,
        question=context.question,
        evidence=context.evidence,
        entity_name=context.entity_name,
        tickers=context.tickers,
        minimum_evidence_count=context.minimum_evidence_count,
        warnings=list(warnings),
        plan_metadata=context.plan_metadata,
    )
