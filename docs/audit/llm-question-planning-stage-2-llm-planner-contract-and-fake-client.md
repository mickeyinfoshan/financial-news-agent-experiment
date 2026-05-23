# LLM Question Planning Stage 2 Audit: LLM Planner Contract And Fake Client

Status: partial

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/llm-question-planning/stages/stage-2-llm-planner-contract-and-fake-client-plan.md`](../completed/llm-question-planning/stages/stage-2-llm-planner-contract-and-fake-client-plan.md)
- Track: [`../completed/llm-question-planning/tracks/stage-2-llm-planner-contract-and-fake-client.md`](../completed/llm-question-planning/tracks/stage-2-llm-planner-contract-and-fake-client.md)
- Stage commit: `4865ffe feat(stage-2): add llm question planner contract`

## Result

LLM Question Planning Stage 2 is partial. The stage adds the LLM planner, compact JSON prompt,
fake-client scenarios, deterministic invalid-output rejection, and structured planning errors, but
strict boolean validation is not directly evidenced: the planner model uses regular Pydantic
`bool` fields and the bad-field test does not isolate boolean-string coercion.

## Implement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Add an `LLMQuestionPlanner` that uses the existing LLM client boundary | Passed | `planning/llm.py` defines `LLMQuestionPlanner` and calls `LLMClient.generate_json` with an `LLMRequest`. |
| Add a compact planner prompt returning only minimal `QuestionPlan` JSON | Passed | `planning/prompts.py` builds a JSON prompt with the minimal planning schema and rules. |
| Validate non-empty `entity_name` and `search_query` | Passed | `PlannerDraft` uses `Field(min_length=1)` plus `strip_required_text` to reject blank strings. |
| Validate uppercase and unique tickers when present | Passed | `normalize_tickers` strips/uppercases ticker values and rejects duplicates. |
| Validate bounded `days` | Passed | `PlannerDraft.days` is bounded by `MIN_PLAN_DAYS` and `MAX_PLAN_DAYS`. |
| Validate positive `minimum_evidence_count` | Passed | `PlannerDraft.minimum_evidence_count` is bounded with `ge=1`. |
| Validate `needs_market_data` and `requires_investment_advice_guard` are booleans | Partial | Fields are typed as `bool`, but no strict boolean validator or `StrictBool` is present; the bad-type scenario also includes other invalid fields, so it does not isolate boolean coercion. |
| Convert invalid output into planning failure or warning object | Passed | `QuestionPlanningError` carries a `RunWarning` for provider errors and invalid model output. |
| Add fake LLM scenarios for valid company, industry, malformed JSON, missing fields, bad field types, and investment-advice downgrade | Passed | `FakeLLMClient` adds `planner_company_nvidia`, `planner_market_move_tesla`, `planner_industry_renewable`, `planner_investment_advice`, and `planner_bad_field_types`; existing malformed/missing/provider scenarios are reused. |
| Keep deterministic safety patterns as guardrails, not the main planner | Passed | This stage does not expand transitional regex planning into the LLM planner; the prompt asks the model for the minimal guard flag. |

## Do Not Implement Checks

| Forbidden scope | Result |
|---|---:|
| Call live OpenAI provider in normal unit tests | Not found; tests use `FakeLLMClient`. |
| Add a planner mode environment variable | Not found. |
| Silently repair invalid model output with hard-coded company logic | Not found; invalid JSON/validation/provider failures raise `QuestionPlanningError`. |
| Generate the final answer in the planner prompt | Not found; prompt says to plan retrieval and not answer the user. |
| Add timeline, impact, or source-family schemas | Not found in the planner contract; it stays at `QuestionPlan` fields. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| Fake LLM planner tests cover Nvidia recent news | Passed | `test_llm_question_planner_accepts_company_plan` uses `planner_company_nvidia`. |
| Fake LLM planner tests cover Tesla today / market move | Passed | `test_llm_question_planner_accepts_market_move_plan` uses `planner_market_move_tesla`. |
| Fake LLM planner tests cover renewable energy industry pressure | Passed | `test_llm_question_planner_accepts_industry_plan_without_ticker` uses `planner_industry_renewable`. |
| Fake LLM planner tests cover investment-advice request | Passed | `test_llm_question_planner_accepts_investment_advice_guard` uses `planner_investment_advice`. |
| Fake LLM planner tests cover malformed planner output | Passed | `test_llm_question_planner_rejects_invalid_output` covers `malformed_json`, missing fields, bad field types, and provider error. |
| Invalid LLM planner output is rejected deterministically | Partial | JSON decode errors, validation errors, and provider errors are converted to `QuestionPlanningError`; strict boolean-type rejection is not directly evidenced. |
| The planner prompt says not to answer the user's question | Passed | `build_question_planning_prompt` includes `Do not answer the user` and `Do not make recommendations or forecasts`. |
| Full pytest and ruff checks pass | Not evidenced | The track records historical pytest/ruff results, but this audit did not use reruns as pass evidence. |

## Deviation Notes

- Boolean validation is weaker than the plan wording. `PlannerDraft` uses regular Pydantic `bool`
  fields for `needs_market_data` and `requires_investment_advice_guard`, and the tests do not show
  that string-like boolean outputs are rejected when all other fields are valid.

## Iteration Impact Assessment

Impact on continued iteration: medium, and the only partial finding with material forward risk.

The current planner contract still uses regular Pydantic `bool` fields for `needs_market_data` and
`requires_investment_advice_guard`. That means string-like model output such as `"yes"` or
`"false"` may be coerced instead of rejected. Those fields control real execution branches:
whether market data is fetched and whether investment-advice requests are downgraded before answer
generation.

This does not invalidate the later archived stages, because their fake scenarios provide proper
boolean values or other invalid fields that are rejected. It does mean future planner, agentic
orchestrator, and repair-loop work should not assume boolean validation is already strict.

Recommended remediation before relying on planner validation as a hard gate: change the planner
draft fields to strict booleans, for example with `StrictBool` or strict field configuration, and
add focused tests where the only invalid values are string booleans for `needs_market_data` and
`requires_investment_advice_guard`.
