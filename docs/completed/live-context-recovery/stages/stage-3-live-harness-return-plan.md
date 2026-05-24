# Stage 3: Live Harness Return Plan

Status: draft

Iteration: `live-context-recovery`

## Goal

Rerun the real goal harness after live-context cleanup and decide the next auto-loop action.

## Implement

- Run full pytest and ruff.
- Run the real goal harness with `.env`, live LLM evaluation, and live providers.
- Record per-case changes compared with `/private/tmp/completion-confidence-routing-post-harness.json`.
- Archive the iteration if complete.
- If cases remain partial or failed, recommend the next iteration from the fresh failures.

## Suggested files

- `docs/track/stage-3-live-harness-return.md`
- `docs/completed/live-context-recovery/`

## Do not implement

- Do not hand-edit answers.
- Do not treat cleaner limited wording as a semantic pass by itself.
- Do not hide source coverage gaps.

## Exit criteria

- Full pytest passes.
- Ruff passes.
- Live goal harness result is recorded.
- Remaining failures, if any, are converted into the next iteration recommendation.
