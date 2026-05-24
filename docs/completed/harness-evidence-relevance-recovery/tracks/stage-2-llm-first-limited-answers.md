# Stage 2 Track: LLM-First Limited Answers

Status: completed

Completed on: 2026-05-24

## Implemented

- Added limited-answer prompt metadata: `answer_mode`, `limited_reason`, and
  `limited_stop_reason`.
- Updated `LLMAnswerGenerator` so successful limited-mode generations return
  `AgentStatus.LIMITED` with `limited_route="llm_limited"`.
- Updated the orchestrator so limited and investment-guardrail paths call the configured LLM answer
  generator when `answer_generator="llm"`, including no-evidence limited refusals.
- Allowed limited-mode LLM drafts to return an empty `supported_claims` list when no evidence was
  supplied.
- Avoided treating unsupported-outcome refusal wording as unsafe investment advice when the answer
  explicitly says a `will double` style claim is unsupported.
- Avoided treating direct advice phrasing as unsafe when it appears inside an explicit refusal such
  as `I cannot say you should buy`.
- Kept template fallback available for provider failure, degradation, or unusable LLM output.
- Added fake LLM coverage for safe investment-context output and integration coverage proving the
  guardrail and no-evidence paths can return LLM-generated limited answers.

## Exit Criteria

- Focused LLM-first limited tests pass: done.
- Full local tests pass: done.
- Traceability and deterministic safety checks remain active: done.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_llm_answer_generator_fake.py tests/unit/test_llm_prompt_builder.py tests/integration/test_agentic_orchestrator.py
```

Result after no-evidence extension: 28 passed.

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result after direct-advice refusal refinement: 208 passed, 6 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src tests
```

Result: passed.

## Deferred Work

- The goal harness still depends on live provider relevance and quota during rerun.
