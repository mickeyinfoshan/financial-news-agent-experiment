# Stage 1: Keyless RSS Provider Plan

Status: planned

Iteration: `live-evidence-coverage-recovery`

## Goal

Add one free, no-key, keyword-capable live news source so `multi` does not collapse to Finnhub-only
when Marketaux is quota-limited.

## Implement

- Add a Google News RSS adapter that:
  - supports ticker, keyword, and industry-shaped requests,
  - uses request query text and optional ticker tokens,
  - applies the request time window using Google News `when:` query terms where possible,
  - parses RSS items into `SourceItem` records,
  - emits structured provider warnings on HTTP, timeout, invalid XML, or empty results.
- Export the adapter from `financial_news_agent.adapters.news`.
- Support `news_provider="google_news_rss"` for focused smoke/debug runs.
- Add the RSS adapter to `news_provider="multi"` after Finnhub and Marketaux.
- Add unit tests for parsing, empty results, provider selection, and multi-source routing.

## Suggested Files

- `src/financial_news_agent/adapters/news/google_news_rss.py`
- `src/financial_news_agent/adapters/news/__init__.py`
- `src/financial_news_agent/pipeline.py`
- `tests/unit/test_google_news_rss_adapter.py`
- `tests/unit/test_news_provider_selection.py`
- `tests/unit/test_multi_source_news_adapter.py`

## Do Not Implement

- Do not add article-page scraping.
- Do not add another paid/keyed provider.
- Do not alter answer prompts in this stage.
- Do not hardcode goal-case companies or industries.

## Exit Criteria

- Unit tests pass for the new adapter and provider selection.
- `multi` reports the RSS provider as query-usable for company and industry requests.
- A live smoke with the new provider returns at least one item for a company query.
- Ruff passes for touched files.
