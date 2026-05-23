# MVP Stage 3 Audit: Live News Path

Status: passed

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/mvp/staged-execution-plan.md`](../completed/mvp/staged-execution-plan.md)
- Track: [`../completed/mvp/tracks/stage-3-live-news-path.md`](../completed/mvp/tracks/stage-3-live-news-path.md)
- Stage commit: `a0fc400 Implement stage 3 live news path`

## Result

MVP Stage 3 passed. The implementation adds one production-shaped Finnhub live-news adapter,
keeps fixture news as the default path, and does not add a second provider, registry, scoring
framework, scraping fallback, filings, transcripts, macro adapters, or market context.

## Implement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Add one production-shaped news adapter | Passed | Stage commit adds `src/financial_news_agent/adapters/news/finnhub.py`. |
| Add config for API key and provider selection | Passed | `config.py` adds `finnhub_api_key` and `request_timeout_seconds`; `pipeline.py` selects `FinnhubNewsAdapter` when `news_provider == "finnhub"`. |
| Add timeouts and bounded retries | Passed | `FinnhubNewsAdapter.__init__` accepts `timeout_seconds` and `max_attempts`; `search` retries timeout, transport, 429, and 5xx responses within `max_attempts`. |
| Add structured warnings for missing keys, quota errors, empty results, and stale data | Passed | `finnhub.py` emits `RunWarning` codes including `news_provider_missing_api_key`, `news_provider_quota_error`, `news_provider_empty_results`, and `news_provider_stale_results`. |
| Add live test skipped clearly when credentials are absent | Passed | `tests/integration/live/test_live_news_adapter.py` uses `pytest.mark.skipif` with `FINNHUB_API_KEY` reason text. |

## Do Not Implement Checks

| Forbidden scope | Result |
|---|---:|
| Second news provider | Not found; the only production-shaped live provider added is Finnhub. |
| Adapter registry | Not found; provider selection is direct config branching in `pipeline.py`. |
| Provider scoring framework | Not found. |
| Scraping fallback | Not found. |
| Filings/transcripts/macro adapters | Not found. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| Fixture path remains the default test path | Passed | `AgentConfig.news_provider` defaults to `fixture`, and existing fixture integration tests still call fixture config. |
| Live adapter can return normalized source items when credentials exist | Passed | `test_success_response_normalizes_source_items` uses a mocked Finnhub response and asserts normalized `SourceItem` data. |
| Provider failures produce warnings, not crashes | Passed | `test_missing_api_key_returns_structured_warning` and `test_quota_error_returns_warning_without_crashing` assert warning responses. |
| The same proof-slice pipeline can run with fixture or live news input | Passed | `pipeline.py` routes fixture and Finnhub adapters through the same `NewsSearchResult` normalization path; `test_live_provider_missing_key_returns_limited_answer_with_warning` exercises the live-provider pipeline path. |

## Deviation Notes

No deviation found.
