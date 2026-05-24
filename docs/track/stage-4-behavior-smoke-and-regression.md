# Stage 4: Behavior Smoke And Regression

Status: completed

Completed on: 2026-05-24

Plan: `docs/plans/useful-answer-recovery-stages/stage-4-behavior-smoke-and-regression-plan.md`

## Implemented Scope

- Extended regression reports with final route, gap reason, follow-up query, partial finding count,
  cited evidence count, usefulness action, and stop reason.
- Classified regression outcomes as `completed`, `useful-partial`, or `hard-limited`.
- Added report assertions for completed, useful-partial, hard-limited, search-more, and safety
  routes.
- Added README documentation for answer outcome routes and a live-smoke snippet that prints source
  titles without credential-bearing URLs.
- Tightened no-ticker low-count follow-up search to avoid broad financial terms that could retrieve
  unrelated evidence.

## Exit Criteria Status

| Exit criterion | Status |
| --- | --- |
| Regression reports distinguish completed, useful-partial, and hard-limited results | Done |
| Reports include gap reason and follow-up query when search-more ran | Done |
| Live-smoke documentation is safe to run without leaking credentials | Done |
| Full pytest and ruff pass | Done |
| Stage track records document the behavior improvement and remaining limitations | Done |

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_regression_harness_unit.py tests/integration/test_regression_harness.py
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_regression_harness_unit.py tests/integration/test_regression_harness.py tests/unit/test_evidence_sufficiency.py tests/integration/test_agentic_evidence_sufficiency.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Results:

- targeted pytest: 14 passed.
- full pytest: 143 passed, 2 skipped.
- ruff: all checks passed.

## Behavior Check

Regression report cases now expose:

- completed route for sufficient evidence,
- useful-partial route for narrow evidence with cited partial findings,
- hard-limited route for zero evidence and safety/provider/planning constraints,
- gap reason and follow-up query when `search_more` ran.

## Deferred Work

- Live provider quality still depends on configured provider coverage.
- Claim-level semantic support verification remains deferred.
- No large benchmark or external tracing system was added.
