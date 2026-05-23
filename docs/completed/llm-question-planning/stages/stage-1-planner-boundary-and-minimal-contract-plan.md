# Stage 1 Plan: Planner Boundary and Minimal Contract

Status: draft

Iteration: [`../llm-question-planning-iteration-plan.md`](../llm-question-planning-iteration-plan.md)

## Goal

Move question planning behind a narrow boundary while keeping the plan model small.

This stage creates the seam needed for LLM planning without changing the whole pipeline at once.
The current hard-coded behavior may exist only as a transitional implementation to preserve tests
until the LLM planner is wired in a later stage.

## Implement

- Add a small planning package.
- Move `QuestionPlan` out of `pipeline.py`.
- Add a `QuestionPlanner` protocol or base class with one async planning method.
- Extend the minimal plan fields to include:
  - `search_query`,
  - `days`,
  - `needs_market_data`,
  - `planning_warnings`.
- Update the pipeline to accept an injected planner.
- Preserve current behavior through a clearly named transitional planner only where needed for
  stage-by-stage migration.
- Add unit tests for the plan model and planner injection path.

## Suggested files

- `src/financial_news_agent/planning/README.md`
- `src/financial_news_agent/planning/__init__.py`
- `src/financial_news_agent/planning/base.py`
- `src/financial_news_agent/planning/models.py`
- `src/financial_news_agent/planning/transitional.py`
- `src/financial_news_agent/pipeline.py`
- `tests/unit/test_question_planning_models.py`
- `tests/integration/test_news_proof_slice.py`

## Do not implement

- Do not add an LLM prompt yet.
- Do not add a planner provider config switch.
- Do not introduce a broad `ResearchPlan`.
- Do not add industry synthesis or impact analysis.
- Do not change storage tables.

## Exit criteria

- The pipeline can consume an injected planner.
- `QuestionPlan` no longer lives only inside `pipeline.py`.
- Existing proof-slice behavior is preserved during the migration stage.
- New planning package has a README.
- Full pytest and ruff checks pass.
