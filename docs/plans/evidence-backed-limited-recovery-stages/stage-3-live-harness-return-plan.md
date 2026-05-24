# Stage 3: Live Harness Return Plan

Status: draft

Iteration: `evidence-backed-limited-recovery`

## Goal

Rerun the real goal harness after evidence-backed limited recovery and decide the next auto-loop
action.

## Implement

- Run full pytest and ruff.
- Run the real goal harness with `.env`, live LLM evaluation, and live providers.
- Record per-case changes compared with `/private/tmp/live-context-recovery-post-harness.json`.
- Archive the iteration if complete.
- If cases remain partial or failed, recommend the next iteration from the fresh failures.

## Suggested files

- `docs/track/stage-3-live-harness-return.md`
- `docs/completed/evidence-backed-limited-recovery/`

## Do not implement

- Do not hand-edit answers.
- Do not hide provider/source coverage gaps.

## Exit criteria

- Full pytest passes.
- Ruff passes.
- Live goal harness result is recorded.
- Remaining failures, if any, are converted into the next iteration recommendation.
