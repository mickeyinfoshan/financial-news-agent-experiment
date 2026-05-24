# Stage 1: Goal Harness Runner Plan

## Goal

Create a repeatable harness runner that executes the `docs/tasks/goal.md` cases against the actual
project agent entry point and captures raw outputs for evaluation.

## Implement

- Add a development harness entry point that runs the goal cases through
  `run_financial_news_answer`.
- Capture case id, question, entry point, configuration, status, route, warnings, trace actions,
  providers, source titles, citation count, evidence count, and final answer.
- Evaluate answerfulness before other quality dimensions.
- Mark a case `blocked` when the project agent cannot be run.
- Keep evaluator-written text separate from captured agent output.

## Suggested files

- `src/financial_news_agent/evaluation/goal_harness.py`
- `tests/unit/test_goal_harness.py`
- `README.md`

## Do not implement

- Do not improve answer generation in this stage.
- Do not call external web search to fill missing case answers.
- Do not replace the existing fixture regression harness.

## Exit criteria

- The harness can run all five goal cases from a command or importable function.
- The report exposes raw final answers and enough metadata to debug failures.
- Tests prove that evaluator-written summaries cannot be mistaken for captured agent answers.
