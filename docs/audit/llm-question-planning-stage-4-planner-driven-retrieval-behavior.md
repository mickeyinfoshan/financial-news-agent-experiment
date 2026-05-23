# LLM Question Planning Stage 4 Audit: Planner-Driven Retrieval Behavior

Status: passed

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/llm-question-planning/stages/stage-4-planner-driven-retrieval-behavior-plan.md`](../completed/llm-question-planning/stages/stage-4-planner-driven-retrieval-behavior-plan.md)
- Track: [`../completed/llm-question-planning/tracks/stage-4-planner-driven-retrieval-behavior.md`](../completed/llm-question-planning/tracks/stage-4-planner-driven-retrieval-behavior.md)
- Stage commit: `cb9626c feat(stage-4): honor planner retrieval fields`

## Result

LLM Question Planning Stage 4 passed. Retrieval uses the plan's query, tickers, days,
minimum-evidence threshold, market-data flag, and investment-advice flag; the stage adds an
industry fixture path without adding full industry taxonomy, another live provider, or impact
analysis.

## Implement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Build `NewsSearchRequest` from `QuestionPlan.search_query`, `tickers`, and `days` | Passed | `pipeline.py` builds `NewsSearchRequest.recent_company_news(plan.search_query, tickers=plan.tickers, days=plan.days, ...)`. |
| Use `QuestionPlan.minimum_evidence_count` for insufficient-evidence decisions | Passed | `pipeline.py` compares `len(news_evidence)` against `plan.minimum_evidence_count` and records that value in warnings. |
| Fetch market data only when `QuestionPlan.needs_market_data` is true and a ticker is available | Passed | `_market_data_for_plan` returns empty market data when `not plan.needs_market_data`; otherwise it requires `plan.tickers` before building `MarketDataRequest`. |
| Return a clear warning when market data is requested without a planned ticker | Passed | `_market_data_for_plan` emits `market_data_missing_planned_ticker` with the planned entity name. |
| Use `QuestionPlan.requires_investment_advice_guard` for the pre-answer limited path | Passed | `pipeline.py` returns a limited answer before answer generation when `plan.requires_investment_advice_guard` is true. |
| Add an industry fixture case that uses a non-ticker query | Passed | `tests/fixtures/news/renewable_energy_recent.json` contains renewable-energy items with empty `symbols`. |
| Ensure fixture news filtering can match planned industry terms without needing a ticker | Passed | `test_fixture_adapter_matches_industry_query_without_ticker` searches renewable-energy terms with `tickers=[]` and asserts matching items. |

## Do Not Implement Checks

| Forbidden scope | Result |
|---|---:|
| Add full industry taxonomy support | Not found. |
| Add a second live news provider | Not found. |
| Add impact analysis | Not found. |
| Make market data mandatory for all industry questions | Not found; market data depends on `needs_market_data` and ticker availability. |
| Infer tickers with hard-coded company dictionaries | Not found. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| A company plan can drive ticker-based news retrieval | Passed | `test_pipeline_can_use_injected_llm_question_planner` injects the Nvidia fake LLM planner and completes with evidence/citations. |
| An industry plan can drive fixture news retrieval without tickers | Passed | `test_pipeline_uses_planner_industry_query_without_ticker` injects `planner_industry_renewable`, completes, and asserts evidence items have empty symbols. |
| A market-move plan can request market data | Passed | `_market_data_for_plan` requests market data when `needs_market_data` is true and a ticker exists; existing market-context tests cover market evidence with a planner whose `needs_market_data` is true. |
| Investment-advice planner output causes a limited answer before answer generation | Passed | `pipeline.py` checks `plan.requires_investment_advice_guard` before calling `answer_generator.generate_answer`; fake planner scenarios include `planner_investment_advice`. |
| Full pytest and ruff checks pass | Not evidenced | The track records historical pytest/ruff results, but this audit did not use reruns as pass evidence. |

## Deviation Notes

No deviation found.
