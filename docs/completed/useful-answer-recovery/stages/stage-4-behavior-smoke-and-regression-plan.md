# Stage 4: Behavior Smoke And Regression Plan

Status: draft

## Goal

Make the improved answer behavior visible and hard to regress.

Regression should show whether the agent produced a useful completed answer, useful partial answer,
or hard limited answer, and why.

## Implement

- Extend regression report fields for:
  - final route: completed, useful-partial, hard-limited,
  - gap reason,
  - follow-up query,
  - partial finding count,
  - cited evidence count,
  - usefulness action,
  - stop reason.
- Add deterministic fixture cases for:
  - enough evidence for completed answer,
  - partial evidence with useful partial answer,
  - zero evidence hard limited answer,
  - gap-aware search-more path,
  - generic framework rejection.
- Add a live-smoke helper command or documented snippet that prints answer, warnings, route,
  action sequence, and source titles without printing credential-bearing URLs.
- Update README with the new completed/partial/hard-limited behavior.

## Suggested files

- `src/financial_news_agent/evaluation/harness.py`
- `tests/unit/test_regression_harness_unit.py`
- `tests/integration/test_regression_harness.py`
- `tests/fixtures/news/`
- `README.md`
- `docs/track/`

## Do Not Implement

- Do not build a large benchmark service.
- Do not add external tracing dependencies.
- Do not include provider API keys or credential-bearing URLs in reports.
- Do not treat regression metadata as a substitute for inspecting answer quality.

## Exit Criteria

- Regression reports distinguish completed, useful-partial, and hard-limited results.
- Reports include gap reason and follow-up query when search-more ran.
- Live-smoke documentation is safe to run without leaking credentials.
- Full pytest and ruff pass.
- Stage track records document the behavior improvement and remaining limitations.
