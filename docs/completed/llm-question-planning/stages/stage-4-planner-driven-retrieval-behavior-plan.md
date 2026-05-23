# Stage 4 Plan: Planner-Driven Retrieval Behavior

Status: draft

Iteration: [`../llm-question-planning-iteration-plan.md`](../llm-question-planning-iteration-plan.md)

## Goal

Make retrieval behavior come from the LLM-generated plan instead of from hard-coded question
patterns.

The pipeline should use the plan's query, tickers, time window, market-data need, and safety flag.

## Implement

- Build `NewsSearchRequest` from `QuestionPlan.search_query`, `tickers`, and `days`.
- Use `QuestionPlan.minimum_evidence_count` for insufficient-evidence decisions.
- Fetch market data only when `QuestionPlan.needs_market_data` is true and a ticker is available.
- Return a clear warning when market data is requested but cannot be fetched because no ticker was
  planned.
- Use `QuestionPlan.requires_investment_advice_guard` for the pre-answer limited path.
- Add an industry fixture case that uses a non-ticker query.
- Ensure fixture news filtering can match planned industry terms without needing a ticker.

## Suggested files

- `src/financial_news_agent/pipeline.py`
- `src/financial_news_agent/adapters/news/fixture.py`
- `src/financial_news_agent/evaluation/harness.py`
- `tests/fixtures/news/renewable_energy_recent.json`
- `tests/unit/test_fixture_news_adapter.py`
- `tests/integration/test_llm_question_planning_path.py`
- `tests/integration/test_regression_harness.py`

## Do not implement

- Do not add full industry taxonomy support.
- Do not add a second live news provider.
- Do not add impact analysis.
- Do not make market data mandatory for all industry questions.
- Do not infer tickers with hard-coded company dictionaries.

## Exit criteria

- A company plan can drive ticker-based news retrieval.
- An industry plan can drive fixture news retrieval without tickers.
- A market-move plan can request market data.
- Investment-advice planner output causes a limited answer before answer generation.
- Full pytest and ruff checks pass.
