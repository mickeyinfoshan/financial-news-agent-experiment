# Stage 2: Temporal Company Evidence

Status: completed

Iteration: provider coverage recovery

Completed on: 2026-05-24

## Implemented Scope

- Finnhub company-news now normalizes usable payload items before applying the final request limit.
- Month-or-longer request windows select a deterministic temporal spread when the provider returns
  more usable items than the request limit.
- Single-day request windows preserve newest-first limit behavior.
- Temporally selected Finnhub items include `selection_strategy=temporal_diversity` metadata for
  diagnostics.
- Added focused tests for month-window temporal selection and single-day newest-first behavior.

## Exit Criteria

- Month-window company-news payloads can return evidence spanning more than the newest one or two
  days when older payload items are available: done.
- Existing same-day and provider-warning behavior remains unchanged: done for single-day limit and
  existing Finnhub warning tests.
- Tests cover temporal selection before the final request limit: done.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_finnhub_news_adapter.py
```

Result: 5 passed.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/adapters/news/finnhub.py tests/unit/test_finnhub_news_adapter.py
```

Result: all checks passed.

## Deferred Work

- Stage 3 will add industry provider expansion for no-ticker industry questions.
- The initiating goal harness is intentionally deferred until the full iteration is completed and
  archived.
