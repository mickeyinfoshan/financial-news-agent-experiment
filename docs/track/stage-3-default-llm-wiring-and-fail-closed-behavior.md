# Stage 3 Track: Default LLM Wiring and Fail-Closed Behavior

Status: implemented

Updated on: 2026-05-23

Plan: [`../plans/llm-question-planning-stages/stage-3-default-llm-wiring-and-fail-closed-behavior-plan.md`](../plans/llm-question-planning-stages/stage-3-default-llm-wiring-and-fail-closed-behavior-plan.md)

## Scope

This stage made the default production planner LLM-driven without adding a planner mode switch.
Pipeline calls without an injected planner now construct `LLMQuestionPlanner` from the existing LLM
provider config. Planning provider failures and invalid output fail closed before retrieval with a
limited answer and planning-specific warning codes.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Wire default planner to `LLMQuestionPlanner` | Done | `_planner_from_config` in `pipeline.py` |
| Reuse existing LLM config | Done | planner uses `config.llm_config` |
| Avoid planner mode config | Done | no planner env or config field added |
| Return limited answer on planning failure | Done | `QuestionPlanningError` catch path |
| Add planning warning codes | Done | `planning_failed`, `planning_output_invalid`, `planning_provider_error`, `planning_missing_credentials` |
| Keep offline tests deterministic | Done | tests inject transitional or fake LLM planners |
| Add default missing-credentials coverage | Done | `test_default_llm_question_planner_fails_closed_without_credentials` |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Calling pipeline without injected planner uses `LLMQuestionPlanner` | Verified | Missing LLM key now fails at planning before retrieval. |
| Missing credentials produce limited answer with planning warnings | Verified | Integration test asserts `planning_failed` and `planning_missing_credentials`. |
| Offline tests remain deterministic through fake injection | Verified | Existing proof-slice tests inject the transitional planner; LLM planner test injects fake client. |
| No planner provider switch exists | Verified | No planner config field or env var added. |
| Full pytest and ruff pass | Verified | Full-suite verification passed. |

## Verification

Commands run on 2026-05-23:

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/integration/test_llm_question_planning_path.py tests/integration/test_news_proof_slice.py tests/integration/test_persisted_run_bundle.py tests/unit/test_answer_generator_selection.py tests/integration/test_regression_harness.py
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/pipeline.py src/financial_news_agent/planning src/financial_news_agent/evaluation/harness.py tests/integration/test_llm_question_planning_path.py tests/integration/test_news_proof_slice.py tests/integration/test_market_context.py tests/integration/test_llm_answer_path_fake.py tests/integration/test_persisted_run_bundle.py tests/unit/test_answer_generator_selection.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
```

Results:

- targeted pytest: 14 passed.
- targeted ruff: all checks passed.
- full pytest: 104 passed, 2 skipped.
- full ruff: all checks passed.
- whitespace check: passed.

## Deferred

Stage 3 intentionally does not make retrieval respect every new plan field or add industry fixture
coverage. Those are covered by Stage 4.
