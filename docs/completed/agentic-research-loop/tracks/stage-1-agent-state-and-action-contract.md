# Stage 1: Agent State And Action Contract

Status: completed

Completed on: 2026-05-23

## Implemented

- Added the `financial_news_agent.agent` package with minimal agent contracts:
  - `ResearchState`,
  - `AgentAction`,
  - `AgentObservation`,
  - `AgentTrace`,
  - `AgentActionType`,
  - `StopReason`.
- Added `AgentTraceBuilder` and `metadata_with_agent_trace` for serialization-safe run metadata.
- Instrumented the existing pipeline with a baseline action trace while preserving current
  behavior.
- Added unit coverage for agent model validation.
- Added integration coverage for completed and limited fixture-backed action traces.

## Exit Criteria

- Unit tests cover state/action/observation validation: met.
- A simple fixture-backed run can record an action sequence in metadata: met.
- The contracts can represent a successful path: met.
- The contracts can represent an insufficient-evidence path: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_agent_models.py tests/integration/test_agent_action_trace.py tests/integration/test_news_proof_slice.py
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/agent src/financial_news_agent/pipeline.py tests/unit/test_agent_models.py tests/integration/test_agent_action_trace.py
```

Results:

- targeted pytest: 9 passed.
- targeted ruff: all checks passed.

## Deferred Work

- Stage 2 will replace the pipeline instrumentation with a real bounded orchestrator.
- Stage 3 will make evidence sufficiency an explicit decision instead of preserving the existing
  minimum-count behavior.
