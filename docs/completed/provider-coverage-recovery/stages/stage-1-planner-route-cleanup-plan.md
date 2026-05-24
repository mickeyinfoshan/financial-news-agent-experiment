# Stage 1: Planner Route Cleanup Plan

## Goal

Remove noisy unsupported market-data routing from no-ticker industry plans while preserving
same-day stock-move market-data behavior.

## Implement

- Normalize LLM question plans after schema validation.
- If a plan asks for market data but has no ticker, downgrade `needs_market_data` to `false`.
- Add a planning warning explaining that market data was skipped because no market-data instrument
  was planned.
- Keep ticker-backed market-move questions, such as Tesla falling today, on the market-data path.
- Update prompt guidance so no-ticker industry or sector pressure questions do not request market
  data unless a supported instrument is explicitly planned.
- Add tests for no-ticker market-data downgrade and ticker-backed market move preservation.

## Suggested Files

- `src/financial_news_agent/planning/llm.py`
- `src/financial_news_agent/planning/prompts.py`
- `tests/unit/test_llm_question_planner.py`
- `tests/integration/test_llm_question_planning_path.py`

## Do Not Implement

- Do not add a live market-data adapter.
- Do not suppress actual market-data warnings when a ticker-backed market-data request is made.
- Do not treat no-ticker industry pressure as a single-stock move.

## Exit Criteria

- A no-ticker LLM plan with `needs_market_data=true` is normalized to `false` with a planning
  warning.
- Tesla same-day market-move plans still request market data.
- The renewable-energy goal path no longer emits `market_data_missing_planned_ticker` solely because
  the planner requested unsupported no-ticker market data.
