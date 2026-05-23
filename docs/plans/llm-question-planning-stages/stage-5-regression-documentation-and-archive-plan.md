# Stage 5 Plan: Regression, Documentation, and Archive

Status: draft

Iteration: [`../llm-question-planning-iteration-plan.md`](../llm-question-planning-iteration-plan.md)

## Goal

Lock in LLM question planning as the documented default and archive the completed iteration
package.

This stage makes the behavior visible to users and keeps future changes from reintroducing the
hard-coded planner path.

## Implement

- Extend the regression harness with planner-aware cases.
- Add report fields for planning status and planning warning codes if useful.
- Document that LLM planning is the default production path.
- Document that tests use fake injection rather than planner mode configuration.
- Document planning failure behavior.
- Add a completion summary.
- Archive the completed package under `docs/completed/llm-question-planning/`.
- Update active plan references after archive.

## Suggested files

- `README.md`
- `src/financial_news_agent/README.md`
- `src/financial_news_agent/evaluation/harness.py`
- `docs/summary/`
- `docs/completed/llm-question-planning/`
- `docs/plans/README.md`
- `docs/track/README.md`
- `tests/integration/test_regression_harness.py`

## Do not implement

- Do not broaden the benchmark suite beyond the small planner regression set.
- Do not introduce LLM-as-judge scoring.
- Do not add a planner configuration switch in docs.
- Do not archive before all stage tracks exist.
- Do not delete completed historical planning records from earlier iterations.

## Exit criteria

- Regression cases cover:
  - Nvidia recent news,
  - Tesla today / market move,
  - renewable energy industry pressure,
  - investment-advice downgrade,
  - planner failure.
- Documentation says default planning is LLM-driven.
- Documentation does not mention a planner provider switch.
- Completed iteration records are archived in the required shape.
- Full pytest, ruff, and markdown link checks pass.
