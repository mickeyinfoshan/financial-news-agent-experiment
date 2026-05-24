# Stage 2: Limited Safety Language Cleanup

Status: completed

Completed on: 2026-05-24

Iteration: `completion-confidence-routing`

## Implemented

- Added a user-facing limited-reason normalization path for hard limited answers.
- Replaced internal safety-check text such as `matched disallowed pattern` with plain language about
  unsupported or unsafe financial claims.
- Replaced internal LLM validation text with plain language about grounding failure.
- Preserved original warning objects and metadata for debugging.
- Added unit coverage for template limited answers and LLM unsafe-answer fallback.

## Exit Criteria

- Unsafe no-evidence answers remain limited: met.
- User-facing answer uses plain evidence/safety language: met.
- Internal regex or validation phrases are absent from final answers: met.
- Focused tests pass: met.
- Ruff passes: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_template_answer_generator.py tests/unit/test_llm_citation_safety_checks.py tests/unit/test_llm_answer_generator_fake.py tests/integration/test_agentic_orchestrator.py
```

Result: 53 passed.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/answering/template.py tests/unit/test_template_answer_generator.py tests/unit/test_llm_citation_safety_checks.py tests/unit/test_llm_answer_generator_fake.py tests/integration/test_agentic_orchestrator.py
```

Result: all checks passed.

## Deferred Work

- This stage does not change safety policy; it only changes what is exposed in the final answer.
- The real harness still needs to confirm whether sparse-noisy output remains semantically passing
  after the wording cleanup.
