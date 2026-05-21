# Stage 3 Track: Live News Path

Status: implemented

Updated on: 2026-05-21

## Scope

This track implements the live-news path from `docs/completed/mvp/staged-execution-plan.md`: one
real provider can feed the same proof-slice pipeline while fixture-backed tests remain the default.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Add one production-shaped news adapter | Done | `src/financial_news_agent/adapters/news/finnhub.py` |
| Add config for API key and provider selection | Done | `src/financial_news_agent/config.py`, `src/financial_news_agent/pipeline.py` |
| Add timeout and bounded retry behavior | Done | `FinnhubNewsAdapter.search` |
| Add structured warnings for missing keys, quota, empty results, stale data, and provider failures | Done | `RunWarning`, `NewsSearchResult`, `FinnhubNewsAdapter` |
| Keep fixture path as default | Done | `AgentConfig.news_provider` defaults to `fixture` |
| Add skipped live test when credentials are absent | Done | `tests/integration/live/test_live_news_adapter.py` |
| Verify same proof-slice pipeline can run fixture or live input | Done | `tests/integration/test_news_proof_slice.py` |
| Document live provider notes | Done | `docs/notes/live-news-provider-notes.md` |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Fixture path remains the default test path | Verified | Existing fixture integration tests passed without live credentials. |
| Live adapter can return normalized source items when credentials exist | Verified | Mocked adapter unit test passed; credentialed live test is skipped when `FINNHUB_API_KEY` is absent. |
| Provider failures produce warnings, not crashes | Verified | Missing-key and quota-warning tests passed. |
| Same proof-slice pipeline can run with fixture or live news input | Verified | Live-provider missing-key pipeline test passed with a limited answer. |

## Verification

Commands run on 2026-05-21:

```text
uv --cache-dir .uv-cache run --extra dev python -c 'from financial_news_agent.adapters.news import FinnhubNewsAdapter; print(FinnhubNewsAdapter.__name__)'
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Results:

- import check printed `FinnhubNewsAdapter`,
- pytest: 20 passed, 1 skipped,
- ruff: all checks passed.

## Deferred

Stage 3 intentionally does not add a second news provider, adapter registry, provider scoring
framework, scraping fallback, filings/transcripts/macro adapters, or market context.
