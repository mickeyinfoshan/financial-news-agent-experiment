# Stage 5 Track: Regression, Documentation, and Archive

Status: implemented

Updated on: 2026-05-23

Plan: [`../stages/stage-5-regression-documentation-and-archive-plan.md`](../stages/stage-5-regression-documentation-and-archive-plan.md)

## Scope

This stage locked in LLM question planning as the default behavior. The regression harness now uses
planner-aware fake LLM scenarios, reports planner metadata, and covers company, market-move,
industry, investment-advice, and planner-failure cases. Documentation now states that there is no
planner configuration switch. The completed iteration package was archived under
`docs/completed/llm-question-planning/`.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Extend regression harness with planner-aware cases | Done | `default_regression_cases` |
| Add planner report fields | Done | `CaseReport.planner`, `planning_warning_codes` |
| Add Tesla market-move fixtures | Done | `tests/fixtures/news/tesla_today.json`, `tests/fixtures/market_data/tesla_today.json` |
| Document LLM planning default | Done | `README.md` |
| Document no planner mode switch | Done | `README.md` |
| Document planning package boundary | Done | `src/financial_news_agent/README.md` |
| Archive completed package | Done | `docs/completed/llm-question-planning/` |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Regression covers Nvidia recent news | Verified | `nvidia_recent_news`. |
| Regression covers Tesla today / market move | Verified | `tesla_market_move_today`. |
| Regression covers renewable-energy industry pressure | Verified | `renewable_energy_industry_pressure`. |
| Regression covers investment-advice downgrade | Verified | `nvidia_investment_advice`. |
| Regression covers planner failure | Verified | `planner_provider_failure`. |
| Documentation says default planning is LLM-driven | Verified | `README.md`. |
| Documentation does not mention a planner provider switch | Verified | `README.md` says none exists. |
| Completed iteration records are archived | Verified | `docs/completed/llm-question-planning/`. |
| Full verification passes | Verified | Full-suite verification passed. |

## Verification

Commands run on 2026-05-23:

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_regression_harness_unit.py tests/integration/test_regression_harness.py
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/evaluation/harness.py tests/unit/test_regression_harness_unit.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
uv --cache-dir .uv-cache run python -c '<inline script checking docs/**/*.md relative links>'
```

Results:

- targeted pytest: 6 passed.
- targeted ruff: all checks passed.
- full pytest: 107 passed, 2 skipped.
- full ruff: all checks passed.
- whitespace check: passed.
- docs markdown link check: `BROKEN_COUNT=0`.

## Deferred

Stage 5 intentionally does not add LLM-as-judge scoring, a large benchmark suite, KMS retrieval,
or a broader research-planning object.
