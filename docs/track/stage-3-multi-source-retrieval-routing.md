# Stage 3 Multi-Source Retrieval Routing

Status: completed

Plan: `../plans/provider-expansion-stages/stage-3-multi-source-retrieval-routing-plan.md`

Completed on: 2026-05-24

## Implemented

- Added `MultiSourceNewsAdapter`.
- Added pipeline support for `news_provider="marketaux"` and `news_provider="multi"`.
- Multi-source routing now skips providers that cannot satisfy the request shape.
- No-ticker requests can route to Marketaux without calling Finnhub company-news.
- Multi-source retrieval preserves successful evidence when another provider returns a warning.
- Multi-source retrieval merges results, deduplicates by URL, and sorts by publication time.
- Evidence sufficiency no longer hard-limits on provider warnings when usable evidence exists.
- Search actions now record `news_providers` and `query_usable_providers` metadata.

## Exit Criteria

| Criteria | Status |
| --- | --- |
| Multi-source mode can return Finnhub evidence even when Marketaux returns a quota/auth warning | Done |
| Multi-source mode can answer no-ticker requests using Marketaux capability without Finnhub missing-ticker warnings | Done |
| Search-more metadata does not pretend query changes help ticker-only providers | Done |
| Focused routing tests pass | Done |

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_multi_source_news_adapter.py tests/unit/test_news_provider_selection.py tests/unit/test_evidence_sufficiency.py tests/unit/test_marketaux_news_adapter.py
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/adapters/news/multi.py src/financial_news_agent/pipeline.py src/financial_news_agent/agent/sufficiency.py src/financial_news_agent/agent/orchestrator.py tests/unit/test_multi_source_news_adapter.py tests/unit/test_news_provider_selection.py tests/unit/test_evidence_sufficiency.py
git diff --check
```

Results:

- focused pytest: 17 passed.
- ruff: all checks passed.
- whitespace check: passed.

## Deferred

- README provider-mode documentation.
- Opt-in live Marketaux smoke test.
- Regression report provider fields.
