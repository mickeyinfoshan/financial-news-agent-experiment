# Stage 2: Minimal Agent Orchestrator

Status: completed

Completed on: 2026-05-24

## Implemented

- Added `AgentOrchestrator`, a bounded runtime loop with `DEFAULT_MAX_AGENT_STEPS`.
- Added `choose_next_action(state)` as the explicit runtime decision point.
- Moved the public pipeline execution path through the orchestrator while keeping the public
  `run_financial_news_answer` and `run_financial_news_answer_async` entrypoints stable.
- Preserved existing planner, news adapter, market-data client, evidence normalization, answer
  generation, and deterministic quality-check behavior.
- Added orchestrator tests for next-action selection and bounded public runtime execution.

## Exit Criteria

- The public runtime can execute through the orchestrator: met.
- The orchestrator records action sequence and observations: met.
- Existing fixture and fake-LLM paths remain deterministic: met for targeted fixture paths.
- The loop stops deterministically on completed or limited answer paths: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/integration/test_agentic_orchestrator.py tests/integration/test_agent_action_trace.py tests/integration/test_news_proof_slice.py tests/integration/test_llm_question_planning_path.py tests/integration/test_market_context.py
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/agent src/financial_news_agent/pipeline.py tests/integration/test_agentic_orchestrator.py tests/integration/test_agent_action_trace.py
```

Results:

- targeted pytest: 16 passed.
- targeted ruff: all checks passed.

## Deferred Work

- Stage 3 will replace the minimal evidence-count check with a richer sufficiency decision.
- Stage 4 will add explicit repair and search-more action handling.
