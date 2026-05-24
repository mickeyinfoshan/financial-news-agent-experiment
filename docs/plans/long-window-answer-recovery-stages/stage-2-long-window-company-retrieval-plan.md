# Stage 2: Long-Window Company Retrieval Plan

Status: draft

## Goal

Improve Finnhub-backed company and ticker retrieval for month-style questions so the agent can find
older relevant evidence when a single provider call returns only the newest cluster.

## Implement

- Add bounded subwindow retrieval for long date ranges in the Finnhub company-news adapter.
- Merge, deduplicate, sort, and then apply the existing temporal diversity selection across all
  subwindow results.
- Keep short-range and same-day requests on the existing single-call path.
- Preserve multi-ticker behavior from provider coverage recovery.
- Add unit tests that assert long windows produce multiple bounded provider requests and merge older
  results deterministically.

## Suggested Files

- `src/financial_news_agent/adapters/news/finnhub.py`
- `tests/unit/test_finnhub_news_adapter.py`

## Do Not Implement

- Do not weaken the evidence-window sufficiency check.
- Do not create unbounded provider fanout or retry loops.
- Do not change harness scoring by hand.

## Exit Criteria

- Month-style ticker requests query multiple subwindows within a small fixed cap.
- Deduplication and temporal selection still produce stable results.
- Short windows remain single-call.
- Focused Finnhub adapter tests pass.
- Ruff and the relevant tests pass.
- A Stage 2 track record is written and committed with the implementation.
