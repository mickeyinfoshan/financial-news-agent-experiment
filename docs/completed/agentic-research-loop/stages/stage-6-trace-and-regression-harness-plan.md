# Stage 6: Trace And Regression Harness Plan

Status: draft

## Goal

Record enough trace and regression data to debug agent behavior without making trace the product,
then close and archive the iteration package.

## Implement

- Extend regression reports with:
  - action sequence,
  - decision reasons,
  - sufficiency result,
  - evaluation action,
  - repair count,
  - final status,
  - warning codes.
- Add fixture or fake-provider cases for:
  - sufficient evidence,
  - evidence window too narrow,
  - search-more path,
  - evaluation fix path,
  - limited answer path.
- Keep reports small and readable.
- Create or update the Stage 6 track file with verification results.
- Write the iteration completion summary.
- Archive the completed package under `docs/completed/agentic-research-loop/`.
- Reset active references in `docs/plans/README.md`, `docs/track/README.md`, and
  `docs/summary/README.md` after the archive is in place.

## Suggested files

- `src/financial_news_agent/evaluation/harness.py`
- `src/financial_news_agent/storage/sqlite.py`
- `README.md`
- `docs/plans/agentic-research-loop-iteration-plan.md`
- `docs/plans/agentic-research-loop-staged-execution-plan.md`
- `docs/plans/agentic-research-loop-stages/`
- `docs/track/`
- `docs/summary/`
- `docs/completed/agentic-research-loop/`
- `tests/integration/test_regression_harness.py`

## Do not implement

- Do not build a large benchmark platform.
- Do not add LangSmith or external tracing requirements.
- Do not treat trace completeness as a substitute for answer quality.
- Do not archive the package until every implemented stage has a track file and verification
  results.

## Exit criteria

- Regression output shows why the agent stopped.
- Regression output shows whether it repaired, searched more, or returned limited.
- Tests verify action sequence and final status for the main paths.
- Documentation records verification commands and remaining deferred work.
- `docs/completed/agentic-research-loop/` contains the iteration plan, staged execution plan,
  stage plans, track records, and completion summary.
- Active planning, tracking, and summary indexes are ready for the next iteration.
