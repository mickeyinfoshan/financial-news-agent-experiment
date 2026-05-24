# Stage 2: Long-Window Company Retrieval

Status: completed

Iteration: long-window answer recovery

Completed on: 2026-05-24

## Implemented Scope

- Added bounded date-subwindow retrieval for long single-ticker Finnhub company-news requests.
- Long windows now split into at most 4 date windows, merge and deduplicate all normalized source
  items, then apply the existing temporal diversity selector across the merged set.
- Short and same-day windows remain on the single-call path.
- Multi-ticker requests keep the provider coverage recovery behavior of one request per ticker, so
  industry representative-ticker expansion does not multiply into subwindow fanout.
- Added unit coverage for month-window subwindow ranges, merged older items, temporal selection,
  and single-day single-call behavior.

## Exit Criteria

- Month-style ticker requests query multiple subwindows within a small fixed cap: done.
- Deduplication and temporal selection still produce stable results: done.
- Short windows remain single-call: done.
- Focused Finnhub adapter tests pass: done.
- Ruff and relevant tests pass: done.

## Verification

```text
uv --cache-dir .uv-cache run pytest tests/unit/test_finnhub_news_adapter.py
```

Result: 7 passed.

```text
uv --cache-dir .uv-cache run ruff check src/financial_news_agent/adapters/news/finnhub.py tests/unit/test_finnhub_news_adapter.py
```

Result: all checks passed.

## Deferred Work

- Stage 3 will run full verification, archive the iteration, and then rerun the initiating goal
  harness.
- Live provider quota can still limit the final harness run even when retrieval is mechanically
  broader.
