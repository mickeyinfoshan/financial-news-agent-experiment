# Stage 2: Live Harness Acceptance Plan

Status: completed

Iteration: `llm-output-repair-recovery`

## Goal

Rerun the actual goal harness after invalid-output recovery and decide whether the auto-loop can
stop or needs another iteration.

## Implement

- Run full pytest and ruff.
- Run the live goal harness against `docs/tasks/goal.md`.
- Record pass/partial/fail results and remaining gaps in a stage track.
- Archive the iteration if complete.

## Suggested files

- `docs/track/stage-2-live-harness-acceptance.md`
- `docs/completed/llm-output-repair-recovery/`

## Do not implement

- Do not manually rewrite failed answers.
- Do not treat semantic partial cases as pass.
- Do not add a provider.

## Exit criteria

- Full pytest passes.
- Ruff passes.
- Live goal harness result is recorded.
- Remaining failures, if any, are converted into the next iteration recommendation.
