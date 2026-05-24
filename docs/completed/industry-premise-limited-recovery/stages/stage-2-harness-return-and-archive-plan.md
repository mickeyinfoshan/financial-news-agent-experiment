# Stage 2: Harness Return And Archive Plan

Status: draft

Iteration: `industry-premise-limited-recovery`

## Goal

Verify the industry-premise fix against focused and full harness runs, then archive the iteration.

## Implement

- Run focused tests and full pytest/ruff.
- Run the live goal harness for `industry_pressure`.
- Run the full live goal harness with default parallel workers.
- Record case changes compared with `/private/tmp/evidence-backed-limited-recovery-post-harness.json`.
- Archive the iteration if complete.

## Suggested files

- `docs/track/stage-2-harness-return-and-archive.md`
- `docs/completed/industry-premise-limited-recovery/`

## Do not implement

- Do not hand-edit answers.
- Do not change the evaluator to make the case pass.
- Do not hide source coverage gaps.

## Exit criteria

- Full pytest passes.
- Ruff passes.
- Focused `industry_pressure` live harness result is recorded.
- Full live harness result is recorded.
- Remaining failures, if any, are converted into the next iteration recommendation.
