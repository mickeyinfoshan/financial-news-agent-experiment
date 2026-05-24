# Stage 1: Max Step Limited Cleanup

Status: completed

Completed on: 2026-05-24

Iteration: `live-context-recovery`

## Implemented

- Removed the extra manual `return_limited` action recorded by the max-step fallback path.
- Kept `StopReason.MAX_STEPS_EXCEEDED` in trace metadata for debugging.
- Changed the user-facing limited reason from `agent exceeded maximum step count` to evidence-based
  wording: the available evidence was not enough to complete a reliable answer.
- Added integration coverage for a bounded max-step run that returns one terminal limited action and
  does not expose max-step internals in the final answer.

## Exit Criteria

- User-facing final answer does not include `max_steps_exceeded`: met.
- Trace still records `max_steps_exceeded`: met.
- Action trace contains one terminal `return_limited`: met.
- Focused integration tests pass: met.
- Ruff passes: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/integration/test_agentic_orchestrator.py
```

Result: 17 passed.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/agent/orchestrator.py tests/integration/test_agentic_orchestrator.py
```

Result: all checks passed.

## Deferred Work

- This stage does not change the max-step budget.
- Stage 2 will address same-day non-trading-day market-move wording.
