# Stage 4 Provider Smoke And Documentation Plan

Status: draft

## Goal

Make provider expansion visible and safe to inspect without leaking credentials or depending on live
quotas in normal tests.

## Implement

- Document provider modes:
  - `fixture`,
  - `finnhub`,
  - `marketaux`,
  - `multi`.
- Add safe smoke commands for multi-source live checks.
- Extend regression or unit coverage to expose provider mode, provider warning codes, and evidence
  providers.
- Add opt-in live Marketaux smoke test if credentials exist.
- Create the final stage track and archive the completed iteration package.

## Suggested Files

- `README.md`
- `tests/integration/live/test_live_marketaux_adapter.py`
- `tests/unit/test_regression_harness_unit.py`
- `src/financial_news_agent/evaluation/harness.py`
- `docs/track/stage-4-provider-smoke-and-documentation.md`

## Do Not Implement

- Do not print provider request URLs containing API keys.
- Do not make live tests fail when credentials are absent.
- Do not add new answer-quality behavior.

## Exit Criteria

- Documentation explains when to use each provider mode.
- Safe smoke commands print provider names, titles, warnings, and route.
- Full pytest and ruff pass.
- Completed iteration package is archived under `docs/completed/provider-expansion/`.
