# Stage 7 Track: Promotion and Documentation

Status: implemented

Updated on: 2026-05-22

Plan: [`../../../plans/llm-answer-generation-stages/stage-7-promotion-and-documentation-plan.md`](../../../plans/llm-answer-generation-stages/stage-7-promotion-and-documentation-plan.md)

## Scope

This stage promotes the LLM path in documentation while keeping local development deterministic.
The README now describes template, fake LLM, and live LLM modes; regression reports now expose
comparison fields; and the completed iteration records have been archived under
`docs/completed/llm-answer-generation/`.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Update README examples for template, fake LLM, and live LLM modes | Done | `README.md` |
| Document structured config and environment overrides | Done | `README.md` |
| Document citation marker format | Done | `README.md` |
| Document latency target versus timeout | Done | `README.md` |
| Document retry and degradation behavior | Done | `README.md` |
| Document prompt version and template hash semantics | Done | `README.md` |
| Document offline and live evaluation commands | Done | `README.md` |
| Extend regression report comparison fields | Done | `src/financial_news_agent/evaluation/harness.py` |
| Archive completed iteration records | Done | `docs/completed/llm-answer-generation/` |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Documented live configuration uses LLM generation for completed answers | Verified | README shows `FINANCIAL_ANSWER_GENERATOR=llm`. |
| Offline tests remain deterministic | Verified | Live smoke tests remain skipped without credentials. |
| Docs clearly state template generation is fallback/test behavior | Verified | README names template mode as offline default and fallback/test support. |
| Regression report can compare template and LLM status, citations, warnings, latency, and failure reasons | Verified | `CaseReport` includes answer generator, citation count, warning data, latency, and validation failure reason. |
| Final verification records `pytest` and `ruff check .` results | Verified | Full pytest and ruff passed on 2026-05-22. |

## Verification

Commands run on 2026-05-22:

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_regression_harness_unit.py tests/integration/test_regression_harness.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
uv --cache-dir .uv-cache run python -c '<inline script checking docs/**/*.md relative links>'
```

Results:

- targeted pytest: 6 passed.
- full pytest: 91 passed, 2 skipped.
- ruff: all checks passed.
- whitespace check: passed.
- docs markdown link check: `BROKEN_COUNT=0`.

## Deferred

Stage 7 intentionally does not delete template support, require live credentials for local tests, or
add investment-recommendation behavior.
