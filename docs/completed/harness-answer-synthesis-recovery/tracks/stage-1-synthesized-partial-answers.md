# Stage 1 Track: Synthesized Partial Answers And Noisy-Evidence Filtering

Status: completed

Completed on: 2026-05-24

## Implemented

- Reworked partial limited answers so they start with a synthesized bottom line, followed by cited
  support, storyline and possible impact, and explicit self-evaluation.
- Allowed investment-advice guardrail cases to return cited non-advisory context when evidence is
  available.
- Updated the investment guardrail reason text to avoid internal stage wording.
- Tightened relevance filtering so provider URLs no longer keep noisy ticker-wrapper articles.
- Added and updated tests for partial synthesis, investment guardrail context, regression harness
  route reporting, and URL-only relevance noise.

## Exit Criteria

- Focused tests pass: done.
- Full local regression tests pass: done.
- Traceability and safety checks remain enforced by existing deterministic tests: done.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_template_answer_generator.py tests/unit/test_evidence_ranking.py tests/integration/test_agentic_orchestrator.py tests/integration/test_agentic_evidence_sufficiency.py tests/integration/test_llm_answer_path_fake.py
```

Result: 27 passed.

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result: 199 passed, 6 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src tests
```

Result: passed.

## Deferred Work

- Full goal-case success still depends on live provider coverage and quota during the harness rerun.
