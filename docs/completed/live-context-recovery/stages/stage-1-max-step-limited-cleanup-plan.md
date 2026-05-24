# Stage 1: Max Step Limited Cleanup Plan

Status: draft

Iteration: `live-context-recovery`

## Goal

Prevent max-step fallback mechanics from becoming the user-facing answer and avoid duplicate
terminal limited actions.

## Implement

- Map `StopReason.MAX_STEPS_EXCEEDED` to a user-facing limited reason about insufficient usable
  evidence or inability to complete within the bounded research loop.
- Preserve `max_steps_exceeded` in trace metadata for debugging.
- Adjust orchestration so hitting the max-step fallback records only one terminal `return_limited`
  action.
- Add focused integration coverage for a bounded-loop run that returns limited without exposing
  `max_steps_exceeded`.

## Suggested files

- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/answering/template.py`
- `tests/integration/test_agentic_orchestrator.py`
- `docs/track/stage-1-max-step-limited-cleanup.md`

## Do not implement

- Do not increase max steps.
- Do not suppress trace stop reason metadata.
- Do not change provider routing.

## Exit criteria

- User-facing final answer does not include `max_steps_exceeded`.
- Trace still records `max_steps_exceeded`.
- Action trace contains one terminal `return_limited`.
- Focused integration tests pass.
- Ruff passes.
