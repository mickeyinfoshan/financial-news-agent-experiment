# Stage 3: Acceptance, Archive, And Harness Return Plan

Status: draft

## Goal

Verify the completed long-window answer recovery iteration, archive it, and return to the initiating
goal harness exactly once after the iteration is complete.

## Implement

- Run full local verification for the iteration.
- Document acceptance results and known limitations in a Stage 3 track record.
- Write the iteration completion summary.
- Archive active plans and tracks under `docs/completed/long-window-answer-recovery/`.
- Update `docs/plans/README.md`, `docs/track/README.md`, and `docs/completed/README.md`.
- Re-run the initiating goal harness after the archive commit.

## Suggested Files

- `docs/track/stage-3-acceptance-archive-and-harness.md`
- `docs/completed/long-window-answer-recovery/`
- `docs/plans/README.md`
- `docs/track/README.md`
- `docs/completed/README.md`

## Do Not Implement

- Do not rerun the initiating goal harness before Stage 3 completes and the iteration is archived.
- Do not replace captured harness answers with manually written answers.
- Do not hide partial or failed cases if the live provider still cannot support them.

## Exit Criteria

- Full tests and ruff pass.
- The iteration package is archived with plans, tracks, and a completion summary.
- The initiating goal harness has been rerun against the actual agent entry point.
- If the harness still has partial or failed cases, the next auto-loop iteration gap is identified.
