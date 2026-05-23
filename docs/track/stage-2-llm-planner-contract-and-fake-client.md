# Stage 2 Track: LLM Planner Contract and Fake Client

Status: implemented

Updated on: 2026-05-23

Plan: [`../plans/llm-question-planning-stages/stage-2-llm-planner-contract-and-fake-client-plan.md`](../plans/llm-question-planning-stages/stage-2-llm-planner-contract-and-fake-client-plan.md)

## Scope

This stage added the LLM-backed question planner contract without making it the default production
path yet. The planner prompts for a minimal JSON `QuestionPlan`, validates the result, and raises a
structured planning error with a warning when provider calls or model output are invalid. Offline
fake LLM scenarios cover company, market-move, industry, investment-advice, and failure paths.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Add `LLMQuestionPlanner` | Done | `src/financial_news_agent/planning/llm.py` |
| Add compact planner prompt | Done | `src/financial_news_agent/planning/prompts.py` |
| Validate planner JSON output | Done | `PlannerDraft` |
| Add structured planning errors | Done | `QuestionPlanningError` |
| Add fake planner LLM scenarios | Done | `FakeLLMClient` planner scenarios |
| Add offline planner tests | Done | `tests/unit/test_llm_question_planner.py` |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Fake planner tests cover company planning | Verified | `planner_company_nvidia`. |
| Fake planner tests cover market-move planning | Verified | `planner_market_move_tesla`. |
| Fake planner tests cover industry planning | Verified | `planner_industry_renewable`. |
| Fake planner tests cover investment-advice downgrade | Verified | `planner_investment_advice`. |
| Fake planner tests cover malformed planner output | Verified | malformed, missing fields, bad field types, and provider error. |
| Planner prompt says not to answer | Verified | Prompt task and rules say to plan only. |

## Verification

Commands run on 2026-05-23:

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_llm_question_planner.py tests/unit/test_fake_llm_client.py tests/unit/test_question_planning_models.py
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/planning src/financial_news_agent/llm/fake.py tests/unit/test_llm_question_planner.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
git diff --check
```

Results:

- targeted pytest: 14 passed.
- targeted ruff: all checks passed.
- full pytest: 102 passed, 2 skipped.
- full ruff: all checks passed.
- whitespace check: passed.

## Deferred

Stage 2 intentionally does not make LLM planning the default, catch planner errors in the pipeline,
or change retrieval behavior. Those are covered by later stages.
