# Stage 2 Track: Template Generator Migration

Status: implemented

Updated on: 2026-05-21

Plan: [`../../../plans/llm-answer-generation-stages/stage-2-template-generator-migration-plan.md`](../../../plans/llm-answer-generation-stages/stage-2-template-generator-migration-plan.md)

## Scope

This stage moves the deterministic template answer implementation into a dedicated
`answering.template` module while preserving the existing user-visible answer behavior. Template
mode is now an explicit fallback and test-support path, and template-only phrase detection is
available for future LLM regression tests.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Move cited-answer construction into `TemplateAnswerGenerator` | Done | `src/financial_news_agent/answering/template.py` |
| Keep `build_limited_answer` available as shared fallback | Done | `src/financial_news_agent/answering/template.py`, `src/financial_news_agent/answering/__init__.py` |
| Preserve claim IDs, citation IDs, warning behavior, and market context | Done | `tests/unit/test_template_answer_generator.py`, existing integration tests |
| Add template-only phrase detection | Done | `contains_template_only_phrase`, `TEMPLATE_ONLY_PHRASES` |
| Keep package-level imports compatible | Done | `src/financial_news_agent/answering/__init__.py` |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Current fixture tests pass through `TemplateAnswerGenerator` | Verified | Targeted integration tests passed. |
| Template output remains stable | Verified | Unit test asserts exact output shape for news plus market evidence. |
| Market data still produces citeable claims | Verified | Integration and unit coverage passed. |
| Insufficient evidence still returns a limited answer | Verified | Existing proof-slice integration test passed. |
| Template-only phrase detection exists for future LLM tests | Verified | Unit test covers positive and negative cases. |

## Verification

Commands run on 2026-05-21:

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_template_answer_generator.py tests/unit/test_answer_generator_selection.py tests/integration/test_news_proof_slice.py tests/integration/test_market_context.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Results:

- targeted pytest: 11 passed,
- full pytest: 38 passed, 1 skipped,
- ruff: all checks passed.

## Deferred

Stage 2 intentionally does not add fake LLM behavior, live provider clients, storage schema
changes, or provider metadata. Those remain later stages.
