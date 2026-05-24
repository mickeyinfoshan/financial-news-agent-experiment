# Stage 2: Temporal Company Evidence Plan

## Goal

Improve company recent-storyline retrieval by preserving relevant evidence across the requested
time window instead of only keeping the newest cluster when provider payloads include older items.

## Implement

- Update Finnhub company-news normalization to parse the usable payload before applying the final
  request limit.
- Add deterministic temporal selection so month-long requests keep a mix of recent and older
  relevant company items when available.
- Preserve existing warnings, parse-error handling, and recency sorting for single-day requests.
- Add trace or metadata where useful to make temporal selection diagnosable.
- Add focused tests with provider payloads spanning multiple dates.

## Suggested Files

- `src/financial_news_agent/adapters/news/finnhub.py`
- `tests/unit/test_finnhub_news_adapter.py`
- `tests/unit/test_multi_source_news_adapter.py`

## Do Not Implement

- Do not weaken evidence sufficiency by declaring narrow evidence complete.
- Do not invent older stories when the provider does not return them.
- Do not remove relevance filtering from the agent.

## Exit Criteria

- Month-window company-news payloads can return evidence spanning more than the newest one or two
  days when older payload items are available.
- Existing same-day and provider-warning behavior remains unchanged.
- Tests cover temporal selection before the final request limit.
