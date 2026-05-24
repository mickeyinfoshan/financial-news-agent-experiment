# Stage 2: Harness Return And Archive Plan

Status: planned

Iteration: `limited-synthesis-recovery`

## Goal

Verify the fallback recovery, rerun live harness checks, archive the iteration, and return to the
auto-loop.

## Implement

- Run focused unit/integration tests.
- Run full local tests and ruff.
- Run focused live `investment_advice_guardrail`.
- Run full live goal harness.
- Write track records and completion summary.
- Archive the iteration under `docs/completed/limited-synthesis-recovery/`.

## Suggested Files

- `docs/track/stage-2-harness-return-and-archive.md`
- `docs/completed/limited-synthesis-recovery/`
- `docs/plans/README.md`
- `docs/track/README.md`

## Do Not Implement

- Do not start another feature inside this stage.
- Do not hide full harness failures.

## Exit Criteria

- Full local tests pass.
- Ruff passes.
- Focused and full live harness reports are recorded.
- Iteration package is archived.
