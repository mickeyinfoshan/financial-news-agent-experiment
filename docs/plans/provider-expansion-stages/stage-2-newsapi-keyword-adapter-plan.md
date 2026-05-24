# Stage 2 NewsAPI Keyword Adapter Plan

Status: draft

## Goal

Add a NewsAPI adapter that can search keyword and industry questions using the existing
`NewsAdapter` contract.

## Implement

- Add `NewsAPINewsAdapter`.
- Add `NEWS_API_KEY` config support.
- Normalize NewsAPI articles into `SourceItem` records.
- Convert provider failures into structured warnings:
  - missing key,
  - quota/rate limit,
  - auth error,
  - timeout/transport,
  - invalid or unexpected payload,
  - empty result.
- Add mocked HTTP unit tests for success, 429, missing key, invalid payload, and normalization.

## Suggested Files

- `src/financial_news_agent/adapters/news/newsapi.py`
- `src/financial_news_agent/adapters/news/__init__.py`
- `src/financial_news_agent/config.py`
- `tests/unit/test_newsapi_news_adapter.py`
- `src/financial_news_agent/adapters/news/README.md`

## Do Not Implement

- Do not make NewsAPI mandatory.
- Do not run live NewsAPI tests by default.
- Do not implement provider aggregation in this stage.

## Exit Criteria

- NewsAPI adapter can search with only a keyword query and date window.
- 429 returns a warning and no uncaught exception.
- No API key returns a warning and no uncaught exception.
- Focused NewsAPI tests pass.
