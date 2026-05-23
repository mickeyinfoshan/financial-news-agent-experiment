# MVP Stage 4 Audit: Market Context

Status: passed

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/mvp/staged-execution-plan.md`](../completed/mvp/staged-execution-plan.md)
- Track: [`../completed/mvp/tracks/stage-4-market-context.md`](../completed/mvp/tracks/stage-4-market-context.md)
- Stage commit: `2c0c706 Implement stage 4 market context`

## Result

MVP Stage 4 passed. The implementation adds fixture-backed price/volume context as citeable
market-data evidence and does not add fundamentals, analyst estimates, short interest,
quantitative forecasts, or investment recommendations.

## Implement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Add minimal market-data client or fixture | Passed | Stage commit adds `src/financial_news_agent/adapters/market_data/base.py` and `fixture.py`. |
| Add price return over the question window | Passed | `FixtureMarketDataClient._source_item_from_payload` extracts `start_price`, `end_price`, and `return_percent`. |
| Add volume context when available | Passed | `FixtureMarketDataClient._source_item_from_payload` extracts `average_volume` and includes it in the excerpt and metadata. |
| Convert market data to `EvidenceItem(source_type = "market_data")` | Passed | `FixtureMarketDataClient` emits `SourceItem(source_type=SourceType.MARKET_DATA)`, and `pipeline.py` normalizes market items through `normalize_sources_to_evidence`. |
| Add staleness/missing-data warnings | Passed | `FixtureMarketDataClient.snapshot` emits `market_data_empty_results` and `market_data_stale_results`; `pipeline.py` emits `market_data_missing_fixture_path`. |

## Do Not Implement Checks

| Forbidden scope | Result |
|---|---:|
| Fundamentals | Not found. |
| Analyst estimates | Not found. |
| Short interest | Not found. |
| Quantitative forecasts | Not found. |
| Buy/sell/hold recommendations | Not found; answer text retains the existing safety caveat that it is not a buy/sell/hold recommendation. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| Market facts can be cited like news facts | Passed | `test_market_context_is_added_as_citeable_evidence` asserts market evidence exists and its evidence IDs are cited. |
| Missing market data produces a warning and keeps the news-only answer usable | Passed | `test_missing_market_fixture_warns_and_keeps_news_answer_usable` asserts completed status, `market_data_missing_fixture_path`, and news-only evidence. |
| Safety checks prevent investment recommendation language | Passed | `answering.py` keeps the non-recommendation caveat, and market-context integration tests call deterministic checks on the result. |

## Deviation Notes

No deviation found.
