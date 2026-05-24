# Stage 1 Provider Capability Contract Plan

Status: draft

## Goal

Make news-provider capabilities explicit so the agent can tell whether a provider supports ticker
company news, keyword search, and industry/no-ticker search.

## Implement

- Add a small provider-capability model to `adapters/news/base.py`.
- Expose capabilities from existing adapters:
  - fixture: broad deterministic support for tests,
  - Finnhub: ticker/company-news support only.
- Add helper logic for checking whether a provider can satisfy a `NewsSearchRequest`.
- Add unit tests that prove no-ticker requests are not considered supported by Finnhub capability.

## Suggested Files

- `src/financial_news_agent/adapters/news/base.py`
- `src/financial_news_agent/adapters/news/fixture.py`
- `src/financial_news_agent/adapters/news/finnhub.py`
- `tests/unit/test_news_provider_capabilities.py`
- `src/financial_news_agent/adapters/news/README.md`

## Do Not Implement

- Do not add Marketaux yet.
- Do not change pipeline provider selection yet.
- Do not change evidence sufficiency thresholds.

## Exit Criteria

- Provider capabilities are first-class code.
- Existing adapter behavior remains unchanged.
- Focused capability tests pass.
