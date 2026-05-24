# Stage 1: Agent State And Action Contract Plan

Status: draft

## Goal

Define the smallest contracts needed for a real agent loop without turning this stage into pure
type work.

## Implement

- Add minimal models for `ResearchState`, `AgentAction`, `AgentObservation`, and `StopReason`.
- Track the original question, current plan, executed actions, retrieved evidence, warnings,
  answer drafts, evaluation result, repair count, and final stop reason.
- Define action types needed by the first loop:
  - create plan,
  - search news,
  - fetch market data,
  - generate answer,
  - evaluate answer,
  - repair answer,
  - search more,
  - return limited,
  - stop completed.
- Add serialization-safe action and observation records for metadata and regression reports.

## Suggested files

- `src/financial_news_agent/agent/README.md`
- `src/financial_news_agent/agent/models.py`
- `src/financial_news_agent/agent/trace.py`
- `tests/unit/test_agent_models.py`
- `tests/integration/test_agent_action_trace.py`

## Do not implement

- Do not implement claim-level verification.
- Do not add LangGraph.
- Do not create multiple specialist agent classes.
- Do not remove `pipeline.py` in this stage.
- Do not build a broad coverage model or industry facet taxonomy.

## Exit criteria

- Unit tests cover state/action/observation validation.
- A simple fixture-backed run can record an action sequence in metadata.
- The contracts can represent this sequence:

```text
create_plan -> search_news -> observe_evidence -> generate_answer -> evaluate_answer -> stop_completed
```

- The contracts can also represent a failed sufficiency path:

```text
create_plan -> search_news -> observe_evidence -> evaluate_evidence -> return_limited
```
