# Stage 5: Goal-Case Acceptance Plan

## Goal

Promote the goal cases into repeatable acceptance coverage and document the recovered behavior.

## Implement

- Wire the goal harness runner into a documented smoke command.
- Add deterministic tests for offline equivalents of the five goal cases.
- Add opt-in live acceptance coverage for configured providers.
- Update README guidance with the harness invocation and expected report fields.
- Create the final stage track record and identify any deferred provider work.

## Suggested files

- `README.md`
- `src/financial_news_agent/evaluation/goal_harness.py`
- `tests/integration/test_goal_harness_acceptance.py`
- `tests/integration/live/test_live_answer_acceptance.py`
- `docs/track/stage-5-goal-case-acceptance.md`

## Do not implement

- Do not make live provider success mandatory for the offline suite.
- Do not treat a generated run report as a substitute for assertions.
- Do not archive the iteration until all stage track records and verification notes exist.

## Exit criteria

- Offline checks cover answerfulness, traceability, safety, and limited-answer behavior.
- Live smoke output is inspectable without exposing credentials.
- The iteration is ready for completion summary and archive work.
