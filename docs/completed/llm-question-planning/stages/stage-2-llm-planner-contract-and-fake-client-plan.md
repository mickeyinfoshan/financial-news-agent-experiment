# Stage 2 Plan: LLM Planner Contract and Fake Client

Status: draft

Iteration: [`../llm-question-planning-iteration-plan.md`](../llm-question-planning-iteration-plan.md)

## Goal

Implement the LLM planning contract with deterministic fake-client coverage.

This stage proves that a small JSON plan can be generated, parsed, validated, and rejected when
unsafe or malformed, without requiring live API credentials.

## Implement

- Add an `LLMQuestionPlanner` that uses the existing LLM client boundary.
- Add a compact planner prompt that asks the model to return only the minimal `QuestionPlan` JSON.
- Validate planner output before it reaches retrieval:
  - `entity_name` and `search_query` must be non-empty,
  - `tickers` must be uppercase and unique when present,
  - `days` must be bounded,
  - `minimum_evidence_count` must be positive,
  - `needs_market_data` and `requires_investment_advice_guard` must be booleans.
- Convert invalid output into a planning failure result or warning object that the pipeline can
  turn into a limited answer in the next stage.
- Add fake LLM scenarios for valid company planning, valid industry planning, malformed JSON,
  missing fields, bad field types, and investment-advice downgrade.
- Keep deterministic safety patterns as guardrails, not as the main planner.

## Suggested files

- `src/financial_news_agent/planning/llm.py`
- `src/financial_news_agent/planning/prompts.py`
- `src/financial_news_agent/llm/fake.py`
- `tests/unit/test_llm_question_planner.py`
- `tests/unit/test_question_planner_validation.py`

## Do not implement

- Do not call the live OpenAI provider in normal unit tests.
- Do not add a planner mode environment variable.
- Do not silently repair invalid model output with hard-coded company logic.
- Do not generate the final answer in the planner prompt.
- Do not add timeline, impact, or source-family schemas.

## Exit criteria

- Fake LLM planner tests cover at least:
  - Nvidia recent news,
  - Tesla today / market move,
  - renewable energy industry pressure,
  - investment-advice request,
  - malformed planner output.
- Invalid LLM planner output is rejected deterministically.
- The planner prompt says not to answer the user's question.
- Full pytest and ruff checks pass.
