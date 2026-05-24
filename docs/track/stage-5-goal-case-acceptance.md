# Stage 5: Goal-Case Acceptance

Status: completed

Iteration: answerfulness recovery

Completed on: 2026-05-24

## Implemented Scope

- Updated the goal harness scoring so expected safety-limited goal cases can pass when their
  captured agent answer is answerful and safe.
- Kept unexpected limited answers as `partial`, so missing credentials or provider failures for
  ordinary company/industry cases do not become false passes.
- Added offline integration coverage for all five `docs/tasks/goal.md` cases through the actual
  `run_financial_news_answer` entry point with deterministic fixtures and fake planners.
- Extended live acceptance gap recognition to include market-data unavailable and non-trading-day
  warning paths.
- Documented goal harness invocation, `--as-of`, report fields, and expected limited-case scoring.

## Exit Criteria

- Offline checks cover answerfulness, traceability, safety, and limited-answer behavior: done.
- Live smoke output is inspectable without exposing credentials: preserved and updated.
- The iteration is ready for completion summary and archive work: done after this stage track.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_goal_harness.py tests/integration/test_goal_harness_acceptance.py tests/integration/live/test_live_answer_acceptance.py
```

Result: 7 passed, 3 skipped.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/evaluation/goal_harness.py tests/unit/test_goal_harness.py tests/integration/test_goal_harness_acceptance.py tests/integration/live/test_live_answer_acceptance.py
```

Result: all checks passed.

## Deferred Work

- Archive the answerfulness recovery iteration package under `docs/completed/`.
- Re-run the initiating goal harness only after the iteration is summarized and archived.
