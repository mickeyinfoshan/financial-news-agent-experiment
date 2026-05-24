# Stage 1: Keyless RSS Provider

Status: completed

Completed on: 2026-05-24

Iteration: `live-evidence-coverage-recovery`

## Implemented

- Added `GoogleNewsRssAdapter` as a free, no-key, keyword-capable news source.
- Added support for `news_provider="google_news_rss"`.
- Added the adapter to `news_provider="multi"` after Finnhub and Marketaux.
- Exported the adapter from `financial_news_agent.adapters.news`.
- Added unit coverage for:
  - RSS item parsing,
  - `when:` time-window query shaping,
  - empty-result warnings,
  - HTTP 429 quota warnings,
  - invalid XML warnings,
  - provider selection,
  - multi-source query-usable provider reporting.

## Live Smoke

Command shape:

```text
uv --cache-dir .uv-cache run python -c "<GoogleNewsRssAdapter live smoke>"
```

Result:

- Company query `Nvidia financial news AI infrastructure stock` returned 5
  `google_news_rss` items and no warnings.
- Industry query `solar stocks pressure rates policy demand margins renewable energy` returned 5
  `google_news_rss` items and no warnings.

Representative returned items:

- `Nvidia Q1 earnings: AI infrastructure outlook 'remains intact' - Yahoo Finance`
- `Baird raises Nvidia stock price target on AI infrastructure growth - Investing.com`
- `ENPH Q1 Deep Dive: Profit Margins Contract as Enphase Navigates Weak U.S. Demand and Competitive Pressures - StockStory`
- `Enphase Energy's SWOT analysis: stock faces tax credit headwinds - Investing.com`

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_google_news_rss_adapter.py tests/unit/test_news_provider_selection.py tests/unit/test_multi_source_news_adapter.py
```

Result: 11 passed.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/adapters/news/google_news_rss.py src/financial_news_agent/adapters/news/__init__.py src/financial_news_agent/pipeline.py tests/unit/test_google_news_rss_adapter.py tests/unit/test_news_provider_selection.py tests/unit/test_multi_source_news_adapter.py
```

Result: all checks passed.

## Deferred Work

- Stage 2 should confirm whether `multi` now contributes RSS evidence in real agent traces and add
  diagnostics if the new provider is still not visible enough in harness reports.
