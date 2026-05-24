# Stage 1: Research Decision Contract Plan

Status: draft

Iteration: `agentic-retrieval-repair`

## Goal

Create a small, typed decision contract that can represent the agent's next research action after
observing plan, evidence, warnings, and optional answer draft.

The contract is the missing bridge between "we observed a bad state" and "the agent chose a better
next action."

## Implement

- Add a `ResearchDecision` or equivalent model with fields for:
  - action: `search_more`, `generate_answer`, `return_limited`, `repair_answer`,
    `stop_completed`,
  - answer mode: `completed`, `partial`, or `limited`,
  - rationale,
  - evidence gap reason,
  - follow-up queries,
  - optional representative entities or tickers,
  - confidence or coverage level.
- Add a `ResearchDecisionPolicy` interface.
- Add a deterministic policy that maps the existing sufficiency and answer evaluation results into
  the new contract.
- Add an LLM-backed policy skeleton only if it can be wired through the existing LLM client and
  tested with `FakeLLMClient`.
- Record the decision contract in the agent trace.
- Keep existing public entry points stable.

## Suggested files

- `src/financial_news_agent/agent/models.py`
- `src/financial_news_agent/agent/orchestrator.py`
- `src/financial_news_agent/agent/sufficiency.py`
- `src/financial_news_agent/agent/evaluation.py`
- `src/financial_news_agent/llm/fake.py`
- `tests/unit/test_agent_models.py`
- `tests/unit/test_agent_evaluation_policy.py`
- `tests/integration/test_agentic_orchestrator.py`

## Do not implement

- Do not change provider adapters.
- Do not add a new news source.
- Do not implement claim-level verification.
- Do not build a broad taxonomy of industry facets.
- Do not rewrite final answer prompt text unless a schema mismatch blocks tests.

## Exit criteria

- A research decision can be serialized into the trace.
- Existing deterministic evidence and answer policies can be expressed through the new decision
  contract.
- Unit tests cover at least:
  - sufficient evidence -> generate or stop path,
  - low evidence -> search more,
  - partial evidence -> partial or limited mode,
  - weak answer -> repair or limited mode.
- Existing agentic orchestrator tests still pass.
- `uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_agent_models.py tests/unit/test_agent_evaluation_policy.py tests/integration/test_agentic_orchestrator.py`
  passes.
- `uv --cache-dir .uv-cache run --extra dev ruff check .` passes.
