# Stage 4 Provider Smoke And Documentation

Status: completed

Plan: `../plans/provider-expansion-stages/stage-4-provider-smoke-and-documentation-plan.md`

Completed on: 2026-05-24

## Implemented

- Documented provider modes: `fixture`, `finnhub`, `marketaux`, and `multi`.
- Documented that Marketaux requires `MARKETAUX_API_KEY` and can be used as the free keyword/news
  source.
- Updated the safe live smoke command to use `news_provider="multi"` and print provider routing
  metadata without exposing credential-bearing request URLs.
- Added regression harness fields for configured `news_provider` and observed
  `evidence_providers`.
- Added an opt-in live Marketaux adapter smoke test that skips when `MARKETAUX_API_KEY` is absent.

## Exit Criteria

| Criteria | Status |
| --- | --- |
| Documentation explains each provider mode | Done |
| Safe smoke command exposes route, warnings, providers, and source titles | Done |
| Regression reports include configured provider and observed evidence providers | Done |
| Live Marketaux smoke is opt-in and credential-safe | Done |

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_regression_harness_unit.py tests/integration/live/test_live_marketaux_adapter.py
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/evaluation/harness.py tests/unit/test_regression_harness_unit.py tests/integration/live/test_live_marketaux_adapter.py
git diff --check
```

Results:

- focused pytest: 6 passed, 1 skipped.
- ruff: all checks passed.
- whitespace check: passed.

## Deferred

- Live end-to-end quality comparison across Meta, Apple, and industry questions.
- Additional non-key public/news sources.
