# Stage 4: Self-Evaluation To Repair Action

Status: completed

Completed on: 2026-05-24

## Implemented

- Added `agent/evaluation.py` with `AnswerEvaluationDecision` and actions:
  - `pass`,
  - `fix`,
  - `redo`,
  - `search_more`,
  - `limited`.
- Connected answer evaluation decisions to the orchestrator.
- Added a bounded repair path for completed answers that are missing the standard
  investment-safety caveat.
- Kept deterministic safety checks as hard gates.
- Added unit tests for pass, fix, search-more, and limited evaluation outcomes.
- Added integration tests proving a fix action is executed and the repaired answer is re-evaluated.

## Exit Criteria

- Low-quality answers can trigger fix, redo, search-more, or limited: met at policy level.
- The action selected by evaluation is visible in metadata: met.
- The orchestrator executes the selected action within the repair budget: met for fix and
  search-more paths.
- Tests cover pass, fix, search-more, and limited evaluation paths: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_agent_evaluation_policy.py tests/integration/test_agent_repair_actions.py tests/integration/test_llm_answer_path_fake.py tests/integration/test_regression_harness.py tests/unit/test_regression_harness_unit.py tests/integration/test_agentic_orchestrator.py tests/integration/test_agentic_evidence_sufficiency.py
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/agent tests/unit/test_agent_evaluation_policy.py tests/integration/test_agent_repair_actions.py
```

Results:

- targeted pytest: 20 passed.
- targeted ruff: all checks passed.

## Deferred Work

- Stage 5 will make storyline and impact quality part of the answer contract.
- Claim-level verification remains deferred.
