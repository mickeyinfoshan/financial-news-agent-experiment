# Stage 2: Answerful Limited Responses

Status: completed

Iteration: answerfulness recovery

Completed on: 2026-05-24

## Implemented Scope

- Reworked completed template answers so they no longer start with the internal
  `Fixture-backed answer for:` phrase.
- Reworked hard-limited answers to lead with a direct explanation of what cannot be answered and
  why.
- Reworked partial-limited answers to lead with a question-specific partial answer, preserve cited
  findings, and separate supported findings from unresolved gaps.
- Added question-aware limited leads for investment-advice and unsupported-upside framing.
- Added `answer_is_answerful` to deterministic checks so generic safe-but-not-answerful outputs are
  caught consistently.
- Updated the goal harness to reuse the deterministic answerfulness check.
- Avoided safety-triggering wording such as unsupported certainty language in generated limited
  answers.
- Updated unit and integration expectations for the new user-facing answer shape.

## Exit Criteria

- Limited answers no longer begin as generic harness/fallback prose: done.
- Partial answers explicitly answer what can be answered and state what cannot: done.
- Deterministic checks fail outputs that are safe but not answerful: done.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_template_answer_generator.py tests/unit/test_answer_quality_checks.py tests/unit/test_goal_harness.py tests/integration/test_llm_answer_path_fake.py
```

Result: 22 passed.

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/integration/test_agentic_evidence_sufficiency.py tests/integration/test_news_proof_slice.py tests/integration/test_regression_harness.py tests/unit/test_answer_generator_selection.py tests/unit/test_llm_provider_degradation.py tests/unit/test_regression_harness_unit.py tests/unit/test_template_answer_generator.py tests/unit/test_answer_quality_checks.py
```

Result: 36 passed.

```text
uv --cache-dir .uv-cache run --extra dev pytest
```

Result: 172 passed, 6 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result: all checks passed.

## Deferred Work

- Stage 3 still needs to improve noisy evidence relevance and provider routing.
- Stage 4 still needs explicit same-day market-move date and market-data context handling.
- The full initiating goal harness should be rerun only after the iteration is completed and
  archived.
