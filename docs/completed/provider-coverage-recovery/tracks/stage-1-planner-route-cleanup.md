# Stage 1: Planner Route Cleanup

Status: completed

Iteration: provider coverage recovery

Completed on: 2026-05-24

## Implemented Scope

- Added post-validation normalization for LLM question plans.
- Plans that request market data without a ticker or supported instrument now downgrade
  `needs_market_data` to `false`.
- The downgrade records `planning_market_data_without_ticker_downgraded` as a planning warning.
- Ticker-backed market-move plans, such as Tesla falling today, still request market data.
- Prompt guidance now tells the planner not to request market data for no-ticker industry or sector
  pressure questions unless it also plans a supported instrument.
- Updated unit and integration coverage for no-ticker market-data downgrades.

## Exit Criteria

- A no-ticker LLM plan with `needs_market_data=true` is normalized to `false` with a planning
  warning: done.
- Tesla same-day market-move plans still request market data: done.
- The renewable-energy goal path no longer emits `market_data_missing_planned_ticker` solely because
  the planner requested unsupported no-ticker market data: covered by the no-ticker planner path.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_llm_question_planner.py tests/integration/test_llm_question_planning_path.py
```

Result: 14 passed.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/planning/llm.py src/financial_news_agent/planning/prompts.py tests/unit/test_llm_question_planner.py tests/integration/test_llm_question_planning_path.py
```

Result: all checks passed.

## Deferred Work

- Stage 2 will improve temporal evidence coverage for company recent-storyline questions.
- The initiating goal harness is intentionally deferred until the full iteration is completed and
  archived.
