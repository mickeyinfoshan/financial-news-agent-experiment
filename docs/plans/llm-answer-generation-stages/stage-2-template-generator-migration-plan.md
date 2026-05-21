# Stage 2 Plan: Template Generator Migration

Status: draft

Created on: 2026-05-21

Parent plan: [`../llm-answer-generation-staged-execution-plan.md`](../llm-answer-generation-staged-execution-plan.md)

## Goal

Move the current deterministic successful-answer behavior behind `TemplateAnswerGenerator` so it
can serve as an explicit fallback and test helper.

## Decisions

- Template mode preserves existing answer text unless a test forces an intentional change.
- `build_limited_answer` remains the shared limited-answer builder.
- Template fallback owns its own insufficient-evidence behavior. Higher-level degradation logic
  should route to template mode and add a warning; it should not duplicate evidence checks.
- Template-only phrases should be detectable so LLM tests can prove they are not accidentally using
  template output.

## Tasks

- Move current cited-answer construction into `TemplateAnswerGenerator`.
- Keep `build_limited_answer` available for template, LLM validation, and provider failure paths.
- Preserve claim IDs, citation IDs, warning behavior, and market-context handling.
- Add a helper or test fixture for template-only phrases such as `Fixture-backed answer for:`.
- Update pipeline tests to assert behavior through generator selection.

## Suggested Files

```text
src/financial_news_agent/answering/template.py
src/financial_news_agent/answering/__init__.py
tests/unit/test_template_answer_generator.py
tests/integration/test_news_proof_slice.py
tests/integration/test_market_context.py
```

## Tests

- Template output for the Nvidia fixture smoke case remains byte-for-byte equivalent or the
  intentional difference is documented in the test.
- Market data still produces citeable claims.
- Insufficient evidence still returns a limited answer.
- Investment-advice requests still downgrade to limited answers.
- Template-only phrase detection is available for later non-template assertions.

## Non-Goals

- Fake LLM behavior.
- Real LLM clients.
- Storage schema changes.
- Provider metadata.

## Exit Criteria

- Current fixture tests pass through `TemplateAnswerGenerator`.
- Template mode is an explicit fallback/test mode, not an implicit pipeline behavior.
- `pytest` and `ruff check .` pass.
