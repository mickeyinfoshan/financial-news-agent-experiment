# Stage 1 Provider Capability Contract

Status: completed

Plan: `../plans/provider-expansion-stages/stage-1-provider-capability-contract-plan.md`

Completed on: 2026-05-24

## Implemented

- Added `NewsProviderCapabilities` to the shared news adapter contract.
- Added `provider_supports_request(...)` for provider/request compatibility checks.
- Exposed fixture capabilities as ticker, keyword, and industry capable.
- Exposed Finnhub capabilities as ticker/company-news only and not query-text driven.
- Documented provider capabilities in the news adapter README.
- Added focused unit tests for Finnhub and fixture capability behavior.

## Exit Criteria

| Criteria | Status |
| --- | --- |
| Provider capabilities are first-class code | Done |
| Existing adapter behavior remains unchanged | Done |
| Focused capability tests pass | Done |

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_news_provider_capabilities.py tests/unit/test_finnhub_news_adapter.py tests/unit/test_fixture_news_adapter.py
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/adapters/news tests/unit/test_news_provider_capabilities.py
git diff --check
```

Results:

- focused pytest: 11 passed.
- ruff: all checks passed.
- whitespace check: passed.

## Deferred

- Marketaux adapter implementation.
- Pipeline routing for `marketaux` and `multi`.
- Search-more behavior changes based on provider capability.
