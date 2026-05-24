# Stage 1: Research Decision Contract

Status: completed

Completed on: 2026-05-24

Iteration: `agentic-retrieval-repair`

## Implemented

- Added a typed `ResearchDecision` contract with:
  - next action,
  - answer mode,
  - rationale,
  - evidence gap reason,
  - follow-up queries,
  - representative entities and tickers,
  - confidence,
  - metadata.
- Added `ResearchDecisionAction` and `AnswerMode` enums.
- Added `ResearchDecisionPolicy` and `DeterministicResearchDecisionPolicy`.
- Mapped existing evidence sufficiency decisions into research decisions.
- Mapped existing answer evaluation decisions into research decisions.
- Recorded research decisions in evidence and answer evaluation trace observations.
- Added unit coverage for serialization and policy mappings.
- Added integration coverage that completed fixture runs now expose a `stop_completed` research
  decision in trace metadata.

## Exit Criteria

- A research decision can be serialized into the trace: met.
- Existing deterministic evidence and answer policies can be expressed through the new decision
  contract: met.
- Unit tests cover sufficient evidence, low evidence, partial evidence, and weak-answer repair
  decisions: met.
- Existing agentic orchestrator tests still pass: met.
- Focused pytest passes: met.
- Ruff passes: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_agent_models.py tests/unit/test_agent_evaluation_policy.py tests/integration/test_agentic_orchestrator.py
```

Result: 25 passed.

```text
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Result: all checks passed.

## Deferred Work

- The orchestrator still primarily routes through the existing `evidence_action` and
  `answer_action` fields. Later stages will make the research decision contract drive more of the
  routing directly.
- The LLM-backed decision policy is not implemented in this stage. This keeps Stage 1 scoped to a
  deterministic bridge and leaves model-backed action selection for a later iteration if needed.
- Search-more is still a single-query retry until Stage 2.
- Industry expansion is still limited until Stage 3.
