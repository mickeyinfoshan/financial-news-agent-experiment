# Stage 2: Minimal Agent Orchestrator Plan

Status: draft

## Goal

Add a bounded orchestrator that uses the existing planner, retrieval adapters, evidence
normalization, answer generator, and checks through an explicit loop.

## Implement

- Add a lightweight orchestrator with a maximum step count.
- Add `choose_next_action(state)` as the runtime decision point.
- Support at least these actions:
  - search news,
  - fetch market data when planned,
  - generate answer,
  - evaluate answer,
  - repair answer,
  - search more,
  - return limited,
  - stop completed.
- Reuse existing config, planner, news adapter, market-data client, answer generator, and
  deterministic checks.
- Preserve fixture-backed deterministic paths.

## Suggested files

- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/agent/models.py`
- `src/financial_news_agent/pipeline.py`
- `tests/integration/test_agentic_orchestrator.py`
- `tests/integration/test_news_proof_slice.py`
- `tests/integration/test_llm_question_planning_path.py`

## Do not implement

- Do not turn the loop into role classes unless the code needs it.
- Do not add parallel retrieval.
- Do not add full evaluator retry policy yet.
- Do not delete the old public entrypoint until behavior is proven.

## Exit criteria

- The public runtime can execute through the orchestrator.
- The orchestrator records action sequence and observations.
- Existing fixture and fake-LLM tests pass after migration.
- The loop stops deterministically on max steps, completed answer, or limited answer.
