# Stage 2 Marketaux Keyword Adapter

Status: completed

Plan: `../plans/provider-expansion-stages/stage-2-marketaux-keyword-adapter-plan.md`

Completed on: 2026-05-24

## Implemented

- Added `MarketauxNewsAdapter`.
- Added `MARKETAUX_API_KEY` configuration.
- Normalized Marketaux `/v1/news/all` articles into `SourceItem` records.
- Added Marketaux capabilities for ticker, keyword, and industry-shaped retrieval.
- Converted missing key, auth/quota, transport, invalid JSON, unexpected payload, parse, and empty
  result cases into structured warnings.
- Added mocked HTTP tests for success, missing key, quota, auth, request params, and payload
  validation.

## Exit Criteria

| Criteria | Status |
| --- | --- |
| Marketaux adapter can search with only a keyword query and date window | Done |
| 429 returns a warning and no uncaught exception | Done |
| No API key returns a warning and no uncaught exception | Done |
| Focused Marketaux tests pass | Done |

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_marketaux_news_adapter.py tests/unit/test_news_provider_capabilities.py
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/adapters/news/marketaux.py tests/unit/test_marketaux_news_adapter.py src/financial_news_agent/config.py src/financial_news_agent/adapters/news/__init__.py
git diff --check
```

Results:

- focused pytest: 11 passed.
- ruff: all checks passed.
- whitespace check: passed.

## Deferred

- Pipeline `news_provider="marketaux"` and `news_provider="multi"` modes.
- Multi-source partial provider failure behavior.
- Live Marketaux smoke test.
