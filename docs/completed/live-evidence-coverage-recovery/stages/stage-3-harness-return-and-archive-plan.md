# Stage 3: Harness Return And Archive Plan

Status: planned

Iteration: `live-evidence-coverage-recovery`

## Goal

Run verification, archive the iteration, and return to the live goal harness to decide whether the
auto-loop can stop or needs another iteration.

## Implement

- Run full local tests and ruff.
- Run focused live smoke for the new provider.
- Run the full live goal harness.
- Write stage track records and completion summary.
- Archive the iteration package under `docs/completed/live-evidence-coverage-recovery/`.
- Update active plan/track indexes.

## Suggested Files

- `docs/track/stage-3-harness-return-and-archive.md`
- `docs/completed/live-evidence-coverage-recovery/`
- `docs/plans/README.md`
- `docs/track/README.md`

## Do Not Implement

- Do not start another provider expansion inside this stage.
- Do not change code based on full harness results without creating or updating a new iteration.

## Exit Criteria

- Full local tests pass.
- Ruff passes.
- Full live harness report is recorded.
- The iteration package is archived.
