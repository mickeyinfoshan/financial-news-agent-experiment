# Stage 1 Track: Generator Boundary and Citation Contract

Status: implemented

Updated on: 2026-05-21

Plan: [`../../../plans/llm-answer-generation-stages/stage-1-generator-boundary-and-citation-contract-plan.md`](../../../plans/llm-answer-generation-stages/stage-1-generator-boundary-and-citation-contract-plan.md)

## Scope

This stage implements the first LLM-answer-generation boundary without changing the current
template answer behavior. The pipeline now selects an answer generator through configuration, and
answer markdown citation markers have a deterministic parser and validation check.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Add `AnswerGenerationContext` | Done | `src/financial_news_agent/answering/base.py` |
| Add `AnswerGenerator` protocol | Done | `src/financial_news_agent/answering/base.py` |
| Convert `answering.py` into an `answering/` package | Done | `src/financial_news_agent/answering/__init__.py` |
| Add explicit template generator path | Done | `src/financial_news_agent/answering/__init__.py` |
| Add generator selection in the pipeline | Done | `src/financial_news_agent/pipeline.py` |
| Add `answer_generator` config | Done | `src/financial_news_agent/config.py` |
| Validate unsupported generator names | Done | `src/financial_news_agent/pipeline.py`, `tests/unit/test_answer_generator_selection.py` |
| Add citation marker extraction helper | Done | `src/financial_news_agent/evaluation/checks.py` |
| Add deterministic citation marker resolution check | Done | `src/financial_news_agent/evaluation/checks.py`, `tests/unit/test_answer_citation_markers.py` |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Pipeline depends on `AnswerGenerator`, not a single concrete answer function | Verified | Completed answer path now calls `answer_generator.generate_answer(...)`. |
| `answer_generator=template` is accepted | Verified | Unit test covers configured template selection. |
| Unsupported generator names fail clearly | Verified | Unit test covers `unsupported answer_generator: llm`. |
| `[ev_...]` style citation markers can be parsed and validated | Verified | Unit tests cover marker extraction, numeric footnotes, raw URLs, unknown evidence IDs, and known evidence IDs. |
| Current integration tests still pass | Verified | Full test suite passed. |

## Verification

Commands run on 2026-05-21:

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_answer_generator_selection.py tests/unit/test_answer_citation_markers.py tests/integration/test_news_proof_slice.py tests/integration/test_market_context.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Results:

- targeted pytest: 13 passed,
- full pytest: 35 passed, 1 skipped,
- ruff: all checks passed.

## Deferred

Stage 1 intentionally does not add LLM clients, prompt construction, JSON output parsing, or any
change to the current template answer wording. Moving template implementation into a dedicated
`template.py` module remains part of Stage 2.
