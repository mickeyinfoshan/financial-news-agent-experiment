# Stage 3 Plan: Default LLM Wiring and Fail-Closed Behavior

Status: draft

Iteration: [`../llm-question-planning-iteration-plan.md`](../llm-question-planning-iteration-plan.md)

## Goal

Make LLM planning the default production path with no planner configuration switch.

If planning cannot produce a valid plan, the pipeline should return a limited answer with a clear
planning warning instead of falling back to hard-coded behavior.

## Implement

- Wire the default planner factory to `LLMQuestionPlanner`.
- Reuse the existing LLM provider configuration where possible; do not add planner-specific mode
  configuration.
- Return a limited answer when planning fails before retrieval.
- Add structured warning codes such as:
  - `planning_failed`,
  - `planning_output_invalid`,
  - `planning_provider_error`,
  - `planning_missing_credentials`.
- Ensure tests inject fake planner or fake LLM behavior instead of switching production mode.
- Remove the transitional planner from the default path.
- Keep the old hard-coded planner out of production execution.

## Suggested files

- `src/financial_news_agent/pipeline.py`
- `src/financial_news_agent/planning/__init__.py`
- `src/financial_news_agent/planning/llm.py`
- `src/financial_news_agent/config.py`
- `tests/integration/test_news_proof_slice.py`
- `tests/integration/test_llm_question_planning_path.py`
- `tests/unit/test_answer_generator_selection.py`

## Do not implement

- Do not add `FINANCIAL_PLANNER` or equivalent planner mode config.
- Do not use a heuristic fallback after LLM planning fails.
- Do not require live credentials for ordinary test runs.
- Do not change the answer generator default as part of this stage.
- Do not hide planning failures as insufficient evidence.

## Exit criteria

- Calling the pipeline without an injected planner uses `LLMQuestionPlanner`.
- Missing credentials or provider errors produce a limited answer with planning-specific warnings.
- Offline tests remain deterministic through fake injection.
- No planner provider switch exists in config or documentation.
- Full pytest and ruff checks pass.
