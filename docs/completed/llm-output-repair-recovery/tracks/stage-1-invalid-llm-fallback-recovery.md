# Stage 1: Invalid LLM Fallback Recovery

Status: completed

Completed on: 2026-05-24

Iteration: `llm-output-repair-recovery`

## Implemented

- Detected invalid LLM limited-generation results through `llm_output_invalid`.
- Reused existing cited partial fallback when evidence exists and the LLM limited result has no
  usable citations.
- Fell back to the non-LLM limited template when no evidence exists and the LLM limited result is
  invalid.
- Preserved LLM validation warnings in the final result.
- Added integration coverage proving invalid LLM limited output with evidence returns cited partial
  findings rather than exposing internal validation text.

## Exit Criteria

- Evidence-present LLM invalid output returns cited partial findings: met.
- Final answer does not expose `LLM output could not be validated`: met in focused test.
- LLM validation warnings remain visible: met.
- Focused integration tests pass: met.
- Ruff passes: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/integration/test_agentic_orchestrator.py tests/integration/test_agentic_evidence_sufficiency.py
```

Result: 18 passed.

```text
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result: all checks passed.

## Deferred Work

- This stage does not retry or repair malformed LLM citations; it only prevents invalid-output
  internals from becoming the user-facing answer.
- Stage 2 will rerun the live goal harness and decide the next auto-loop action.
