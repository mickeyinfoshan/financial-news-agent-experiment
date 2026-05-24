# Stage 2: Retrieval Breadth And Diagnostics

Status: completed

Completed on: 2026-05-24

Iteration: `live-evidence-coverage-recovery`

## Implemented

- Added provider coverage metadata to search observations:
  - `raw_news_providers`,
  - `kept_news_providers`,
  - `raw_news_provider_counts`,
  - `kept_news_provider_counts`,
  - `provider_warning_codes`.
- Added provider diagnostics to goal harness case reports:
  - `news_providers`,
  - `query_usable_providers`,
  - `evidence_provider_counts`,
  - `provider_warning_codes`.
- Added unit coverage that goal harness reports provider coverage metadata.

## Focused Live Agent Smoke

Command shape:

```text
set -a && source .env && uv --cache-dir .uv-cache run python -c "<run_financial_news_answer smoke>"
```

Configuration:

- Question: `What happened to Nvidia over the last month?`
- News provider: `multi`
- Answer generator: `template`
- Planner: deterministic fake Nvidia planner
- As-of: `2026-05-24T00:00:00+00:00`

Result:

- Status: `completed`
- Evidence providers: `finnhub`, `google_news_rss`
- Evidence count: 4
- `search_action_metadata.news_providers`: `finnhub`, `marketaux`, `google_news_rss`
- `search_action_metadata.query_usable_providers`: `marketaux`, `google_news_rss`
- `search_observation_metadata.raw_news_provider_counts`: `finnhub: 7`,
  `google_news_rss: 3`
- `search_observation_metadata.kept_news_provider_counts`: `finnhub: 1`,
  `google_news_rss: 3`
- Marketaux warning: `news_provider_quota_error`, HTTP status `402`

Representative kept RSS evidence:

- `Nvidia's Impressive Earnings Fall Flat with Investors. Has The Stock Lost Its Edge? - Investopedia`
- `Nvidia Rides Blistering Chip Sales to Another Record Quarter - WSJ`
- `Record $81.6B Q1 revenue as NVIDIA (NASDAQ: NVDA) boosts dividend - Stock Titan`

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_goal_harness.py tests/integration/test_agentic_orchestrator.py
```

Result: 33 passed.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/agent/orchestrator.py src/financial_news_agent/evaluation/goal_harness.py tests/unit/test_goal_harness.py
```

Result: all checks passed.

## Deferred Work

- Stage 3 should run the full local suite, ruff, and full live goal harness to measure whether the
  provider coverage improvement converts partial core cases into pass or better partial outputs.
