# Stage 1 Plan: Generator Boundary and Citation Contract

Status: draft

Created on: 2026-05-21

Parent plan: [`../llm-answer-generation-staged-execution-plan.md`](../llm-answer-generation-staged-execution-plan.md)

## Goal

Make answer generation replaceable without changing user-visible behavior, and define the citation
marker contract before any LLM output is accepted.

## Decisions

- The canonical generated-answer citation marker is `[evidence_id]`, for example `[ev_001]`.
- Multiple citations use adjacent markers: `[ev_001][ev_002]`.
- Numeric footnotes such as `[1]` and raw URLs are not accepted citation markers in this iteration.
- The citation marker parser should only extract IDs that match current `EvidenceItem.evidence_id`
  shape. Unknown markers are validation failures, not warnings.
- The pipeline should call an `AnswerGenerator` interface; generator selection is configuration,
  not branch logic scattered through the pipeline.

## Tasks

- Add `AnswerGenerationContext` with run ID, question, plan metadata, evidence, and warnings.
- Add `AnswerGenerator` protocol or abstract base.
- Add generator selection in the pipeline.
- Add `answer_generator` config with supported value `template`.
- Add validation for unsupported generator names.
- Add citation marker extraction helper.
- Add a deterministic check that bracketed evidence markers resolve to current evidence IDs.

## Suggested Files

```text
src/financial_news_agent/answering/base.py
src/financial_news_agent/answering/__init__.py
src/financial_news_agent/config.py
src/financial_news_agent/pipeline.py
src/financial_news_agent/evaluation/checks.py
tests/unit/test_answer_generator_selection.py
tests/unit/test_answer_citation_markers.py
```

## Tests

- `answer_generator=template` selects the template generator.
- Unknown generator names raise a clear config error.
- `[ev_001]` extracts `ev_001`.
- `[ev_001][ev_002]` extracts both IDs in order.
- `[1]`, raw URLs, and unknown evidence IDs fail validation.
- Existing fixture integration tests remain green.

## Non-Goals

- LLM clients.
- Prompt construction.
- JSON output parsing.
- Changing template answer wording.

## Exit Criteria

- Pipeline depends on `AnswerGenerator`, not a single concrete answer function.
- Citation marker format is documented and tested.
- Current integration tests still pass.
