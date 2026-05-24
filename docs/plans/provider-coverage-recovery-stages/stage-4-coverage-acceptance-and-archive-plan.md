# Stage 4: Coverage Acceptance And Archive Plan

## Goal

Promote the remaining provider-coverage goal gaps into acceptance coverage, summarize the
iteration, archive it, and then return to the initiating harness.

## Implement

- Add or update deterministic tests for the two remaining goal gaps:
  `company_recent_storyline` and `industry_pressure`.
- Update documentation for provider coverage behavior and remaining live-provider limitations.
- Create the final stage track record.
- Write the iteration completion summary and archive the package under
  `docs/completed/provider-coverage-recovery/`.
- After archive commit, rerun the initiating goal harness against the actual agent entry point.

## Suggested Files

- `README.md`
- `tests/integration/test_goal_harness_acceptance.py`
- `tests/integration/live/test_live_answer_acceptance.py`
- `docs/track/stage-4-coverage-acceptance-and-archive.md`
- `docs/completed/provider-coverage-recovery/`

## Do Not Implement

- Do not make live provider success mandatory for offline tests.
- Do not rerun the initiating goal harness before the iteration is archived.
- Do not call the iteration done if stage tracks or verification notes are missing.

## Exit Criteria

- Offline acceptance covers temporal company evidence and industry expansion.
- Full tests and ruff pass.
- The iteration is archived and the initiating harness is rerun once afterward.
