# Stage 1 Track: Planner Boundary and Minimal Contract

Status: implemented

Updated on: 2026-05-23

Plan: [`../plans/llm-question-planning-stages/stage-1-planner-boundary-and-minimal-contract-plan.md`](../plans/llm-question-planning-stages/stage-1-planner-boundary-and-minimal-contract-plan.md)

## Scope

This stage moved question planning behind a narrow package boundary while preserving the existing
proof-slice behavior. `QuestionPlan` now lives in the planning package, the pipeline accepts an
injected planner, and the old hard-coded behavior is isolated in a clearly named transitional
planner for migration only.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Add planning package and README | Done | `src/financial_news_agent/planning/` |
| Move `QuestionPlan` out of `pipeline.py` | Done | `planning/models.py` |
| Add planner protocol | Done | `planning/base.py` |
| Add transitional planner | Done | `planning/transitional.py` |
| Let pipeline accept injected planner | Done | `run_financial_news_answer(..., planner=...)` |
| Preserve existing proof-slice behavior | Done | targeted integration tests |
| Add planning model tests | Done | `tests/unit/test_question_planning_models.py` |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Pipeline can consume an injected planner | Verified | Pipeline accepts sync and async planner injection paths. |
| `QuestionPlan` no longer lives only inside `pipeline.py` | Verified | Plan model is under `financial_news_agent.planning`. |
| Existing proof-slice behavior is preserved | Verified | News and market-context integration tests passed. |
| New planning package has a README | Verified | `src/financial_news_agent/planning/README.md` exists. |
| Targeted pytest and ruff pass | Verified | See verification. |

## Verification

Commands run on 2026-05-23:

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_question_planning_models.py tests/integration/test_news_proof_slice.py tests/integration/test_market_context.py
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/pipeline.py src/financial_news_agent/planning tests/unit/test_question_planning_models.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
```

Results:

- targeted pytest: 8 passed.
- targeted ruff: all checks passed.
- full pytest: 93 passed, 2 skipped.
- full ruff: all checks passed.
- whitespace check: passed.

## Deferred

Stage 1 intentionally does not add LLM planning, default LLM wiring, planner failure handling, or
industry fixture behavior. Those are covered by later stages in this iteration.
