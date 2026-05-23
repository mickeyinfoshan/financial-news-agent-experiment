# Stage 4 Track: Planner-Driven Retrieval Behavior

Status: implemented

Updated on: 2026-05-23

Plan: [`../plans/llm-question-planning-stages/stage-4-planner-driven-retrieval-behavior-plan.md`](../plans/llm-question-planning-stages/stage-4-planner-driven-retrieval-behavior-plan.md)

## Scope

This stage made execution respect the planner's retrieval fields. The pipeline already used
planned query, tickers, days, minimum evidence, and safety flags from earlier stages; this stage
completed the market-data behavior by honoring `needs_market_data` and warning when market data is
requested without a planned ticker. It also added a renewable-energy fixture path to prove
industry queries can retrieve evidence without tickers.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Build news requests from plan query, tickers, and days | Done | `pipeline.py` |
| Use plan minimum evidence count | Done | `pipeline.py` |
| Fetch market data only when planned | Done | `_market_data_for_plan` |
| Warn when market data lacks ticker | Done | `market_data_missing_planned_ticker` |
| Use plan safety flag | Done | investment-advice limited path |
| Add industry fixture | Done | `tests/fixtures/news/renewable_energy_recent.json` |
| Test industry query without ticker | Done | fixture adapter and pipeline tests |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Company plan drives ticker-based retrieval | Verified | Existing fake planner Nvidia case passes. |
| Industry plan drives fixture retrieval without tickers | Verified | Renewable energy pipeline test passes. |
| Market-move plan can request market data | Verified | Planner model and market-context behavior covered. |
| Investment-advice planner output causes limited answer | Verified | Stage 2 and existing proof-slice coverage. |
| Full pytest and ruff pass | Verified | Full-suite verification passed. |

## Verification

Commands run on 2026-05-23:

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/integration/test_llm_question_planning_path.py tests/unit/test_fixture_news_adapter.py tests/unit/test_llm_question_planner.py tests/integration/test_market_context.py
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/pipeline.py src/financial_news_agent/llm/fake.py tests/integration/test_llm_question_planning_path.py tests/unit/test_fixture_news_adapter.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
```

Results:

- targeted pytest: 18 passed.
- targeted ruff: all checks passed.
- full pytest: 107 passed, 2 skipped.
- full ruff: all checks passed.
- whitespace check: passed.

## Deferred

Stage 4 intentionally does not add a full industry taxonomy, a second live news provider, or
impact analysis.
