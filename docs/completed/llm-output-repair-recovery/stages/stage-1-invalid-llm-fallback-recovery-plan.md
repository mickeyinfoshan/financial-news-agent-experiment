# Stage 1: Invalid LLM Fallback Recovery Plan

Status: draft

Iteration: `llm-output-repair-recovery`

## Goal

Prevent invalid LLM output details from becoming the user-facing answer when usable evidence exists.

## Implement

- Detect LLM limited-generation results that have evidence but no citations because validation
  failed.
- Reuse the existing cited partial fallback path in that case.
- Preserve LLM validation warnings in the final result.
- Add tests for evidence-present invalid LLM fallback recovery.

## Suggested files

- `src/financial_news_agent/agent/orchestrator.py`
- `tests/integration/test_agentic_orchestrator.py`
- `docs/track/stage-1-invalid-llm-fallback-recovery.md`

## Do not implement

- Do not loosen citation validation.
- Do not add retry or prompt repair yet.
- Do not suppress warnings from metadata/trace.

## Exit criteria

- Evidence-present LLM invalid output returns cited partial findings, not an internal validation
  message.
- No-evidence invalid output still returns an honest limited answer.
- Focused integration tests pass.
- Ruff passes.
