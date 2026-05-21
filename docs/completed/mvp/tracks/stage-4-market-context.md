# Stage 4 Track: Market Context

Status: implemented

Updated on: 2026-05-21

## Scope

This track implements the market-context stage from `docs/completed/mvp/staged-execution-plan.md`:
price/volume context can be added as citeable evidence without turning the agent into a
forecasting or recommendation system.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Add minimal market-data client contract | Done | `src/financial_news_agent/adapters/market_data/base.py` |
| Add fixture-backed market-data adapter | Done | `src/financial_news_agent/adapters/market_data/fixture.py` |
| Add Nvidia market-data fixture | Done | `tests/fixtures/market_data/nvidia_recent.json` |
| Convert market data to `EvidenceItem(source_type = "market_data")` | Done | `FixtureMarketDataClient`, `normalize_sources_to_evidence` |
| Add price return and volume context to cited answers | Done | `src/financial_news_agent/answering.py` |
| Warn when market data is configured but missing/stale/empty | Done | `FixtureMarketDataClient`, `src/financial_news_agent/pipeline.py` |
| Keep missing market data non-blocking | Done | `tests/integration/test_market_context.py` |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Market facts can be cited like news facts | Verified | `test_market_context_is_added_as_citeable_evidence` passed. |
| Missing market data produces a warning and keeps the news-only answer usable | Verified | `test_missing_market_fixture_warns_and_keeps_news_answer_usable` passed. |
| Safety checks prevent investment recommendation language | Verified | Existing deterministic safety checks passed with market context enabled. |

## Verification

Commands run on 2026-05-21:

```text
uv --cache-dir .uv-cache run --extra dev python -c 'from financial_news_agent.adapters.market_data import FixtureMarketDataClient; print(FixtureMarketDataClient.__name__)'
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
set -a; source .env; set +a; uv --cache-dir .uv-cache run --extra dev pytest
```

Results:

- import check printed `FixtureMarketDataClient`,
- pytest: 24 passed, 1 skipped without loading live credentials,
- pytest with live credentials loaded: 25 passed,
- ruff: all checks passed.

## Deferred

Stage 4 intentionally does not add fundamentals, analyst estimates, short interest,
quantitative forecasts, or buy/sell/hold recommendations.
