# Stage 3: Live Smoke And Archive Plan

## Goal

Verify the completed iteration against broad live behavior, then close and archive the iteration
package.

## Implement

- Run focused local tests and full dev tests.
- Run ruff.
- Run live or live-adjacent smoke with the configured LLM and real providers.
- Include more than the original acceptance cases. At minimum cover:
  - English company,
  - English industry,
  - Chinese industry,
  - non-US/non-English sector,
  - investment-advice guardrail.
- Record outputs with status, stop reason, evidence count, citation count, warnings, and short answer
  excerpts.
- Write the completion summary.
- Archive plans and tracks under `docs/completed/generalized-answer-quality/`.
- Return to the initiating harness and document whether another iteration is needed.

## Suggested Files

- `docs/track/stage-3-live-smoke-and-archive.md`
- `docs/summary/generalized-answer-quality-completion-summary.md`
- `docs/completed/generalized-answer-quality/`

## Do Not Implement

- Do not start a new feature stage during archive.
- Do not hide failed live cases; record them as limitations or next-iteration inputs.
- Do not treat provider quota/auth failures as fixed by this iteration.

## Exit Criteria

- Full test command passes or any failure is recorded with a clear reason.
- Ruff passes.
- Live smoke results are recorded.
- Completion summary exists.
- Completed package is archived.
- Stage 3 commit closes the iteration.
