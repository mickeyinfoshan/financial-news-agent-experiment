from datetime import UTC, datetime, timedelta

from financial_news_agent.answering import (
    AnswerGenerationContext,
    DegradingAnswerGenerator,
    ProviderFailureState,
    TemplateAnswerGenerator,
    build_limited_answer,
)
from financial_news_agent.models import (
    AgentResult,
    AgentStatus,
    EvidenceItem,
    RunWarning,
    SourceItem,
)

NOW = datetime(2026, 5, 22, tzinfo=UTC)


def test_degrading_generator_enters_cooldown_after_repeated_provider_failures() -> None:
    primary = ProviderFailureGenerator()
    state = ProviderFailureState()
    generator = DegradingAnswerGenerator(
        primary,
        fallback=TemplateAnswerGenerator(),
        failure_threshold=2,
        cooldown_seconds=60,
        state=state,
        clock=_clock([NOW, NOW + timedelta(seconds=1), NOW + timedelta(seconds=2)]),
    )
    context = _context()

    first = generator.generate_answer(context)
    second = generator.generate_answer(context)
    third = generator.generate_answer(context)

    assert first.status == AgentStatus.LIMITED
    assert second.status == AgentStatus.COMPLETED
    assert third.status == AgentStatus.COMPLETED
    assert primary.calls == 2
    assert state.consecutive_failures == 2
    assert state.degraded_until == NOW + timedelta(seconds=61)
    assert "Based on the cited evidence" in second.final_answer
    assert "Based on the cited evidence" in third.final_answer
    assert second.metadata["degraded_from_llm"] is True
    assert third.metadata["degraded_from_llm"] is True
    assert "llm_provider_error" in _warning_codes(second)
    assert "llm_degraded_to_template" in _warning_codes(second)
    assert "llm_degraded_to_template" in _warning_codes(third)
    third_degraded = next(
        warning for warning in third.warnings if warning.code == "llm_degraded_to_template"
    )
    assert third_degraded.metadata["skipped_live_call"] is True


def test_degrading_generator_resets_failures_after_primary_success() -> None:
    primary = FailingThenSuccessfulGenerator()
    state = ProviderFailureState()
    generator = DegradingAnswerGenerator(
        primary,
        fallback=TemplateAnswerGenerator(),
        failure_threshold=2,
        cooldown_seconds=60,
        state=state,
        clock=_clock([NOW, NOW + timedelta(seconds=1)]),
    )
    context = _context()

    first = generator.generate_answer(context)
    second = generator.generate_answer(context)

    assert first.status == AgentStatus.LIMITED
    assert second.status == AgentStatus.COMPLETED
    assert state.consecutive_failures == 0
    assert state.degraded_until is None
    assert "llm_provider_error" not in _warning_codes(second)


def test_degrading_generator_preserves_limited_fallback_result() -> None:
    primary = ProviderFailureGenerator()
    generator = DegradingAnswerGenerator(
        primary,
        fallback=LimitedFallbackGenerator(),
        failure_threshold=1,
        cooldown_seconds=60,
        state=ProviderFailureState(),
        clock=_clock([NOW]),
    )

    result = generator.generate_answer(_context())

    assert result.status == AgentStatus.LIMITED
    assert "fallback_limited" in _warning_codes(result)
    assert "llm_degraded_to_template" in _warning_codes(result)
    assert "llm_provider_error" in _warning_codes(result)


class ProviderFailureGenerator:
    def __init__(self) -> None:
        self.calls = 0

    def generate_answer(self, context: AnswerGenerationContext) -> AgentResult:
        self.calls += 1
        return build_limited_answer(
            run_id=context.run_id,
            question=context.question,
            evidence=context.evidence,
            reason="provider failed",
            warnings=[
                *context.warnings,
                RunWarning(
                    code="llm_provider_error",
                    message="provider failed",
                    provider="openai",
                    retryable=True,
                ),
            ],
        )


class FailingThenSuccessfulGenerator(ProviderFailureGenerator):
    def generate_answer(self, context: AnswerGenerationContext) -> AgentResult:
        if self.calls == 0:
            return super().generate_answer(context)
        self.calls += 1
        return TemplateAnswerGenerator().generate_answer(context)


class LimitedFallbackGenerator:
    def generate_answer(self, context: AnswerGenerationContext) -> AgentResult:
        return build_limited_answer(
            run_id=context.run_id,
            question=context.question,
            evidence=context.evidence,
            reason="fallback could not answer",
            warnings=[
                *context.warnings,
                RunWarning(
                    code="fallback_limited",
                    message="fallback could not answer",
                    retryable=False,
                ),
            ],
        )


def _context() -> AnswerGenerationContext:
    return AnswerGenerationContext(
        run_id="run-1",
        question="What happened to Nvidia?",
        evidence=[_evidence()],
        entity_name="Nvidia",
        tickers=["NVDA"],
        minimum_evidence_count=1,
        warnings=[],
    )


def _evidence() -> EvidenceItem:
    source = SourceItem(
        source_id="news-1",
        provider="fixture",
        title="Nvidia supply update",
        published_at=NOW,
        retrieved_at=NOW,
        excerpt="Nvidia described supply availability and cloud demand for accelerators.",
        raw_payload={"id": "news-1"},
        metadata={"symbols": ["NVDA"]},
    )
    return EvidenceItem.from_source(source, run_id="run-1", evidence_id="ev_001_news")


def _warning_codes(result: AgentResult) -> set[str]:
    return {warning.code for warning in result.warnings}


def _clock(values: list[datetime]):
    iterator = iter(values)
    last = values[-1]

    def now() -> datetime:
        nonlocal last
        try:
            last = next(iterator)
        except StopIteration:
            pass
        return last

    return now
