# Stage 1: Completed Answer Scope Veto

Status: completed

Completed on: 2026-05-24

Iteration: `completion-confidence-routing`

## Implemented

- Broadened the completed-answer scope-failure gate with generic premise and verification phrases:
  `does not show`, `does not establish`, `does not verify`, `does not prove`, `cannot support a
  complete`, and related contractions.
- Kept the gate scoped to `AgentStatus.COMPLETED`; limited answers can still disclose missing
  evidence without failing this check.
- Added unit coverage for the live harness style failure where a completed answer says the supplied
  evidence does not show the user's premise.
- Added an orchestrator integration case proving a renewable-style completed LLM draft is demoted to
  limited before `stop_completed`.
- Added a fake LLM scenario for the live failure phrase.

## Exit Criteria

- Scope-failure phrase tests pass: met.
- Renewable-style completed output is demoted before `stop_completed`: met.
- Focused integration tests pass: met.
- Ruff passes: met.

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_answer_quality_checks.py tests/integration/test_agentic_orchestrator.py
```

Result: 27 passed.

```text
uv --cache-dir .uv-cache run --extra dev ruff check src/financial_news_agent/evaluation/checks.py src/financial_news_agent/llm/fake.py tests/unit/test_answer_quality_checks.py tests/integration/test_agentic_orchestrator.py
```

Result: all checks passed.

## Deferred Work

- This stage does not solve source coverage gaps for Nvidia or investment-advice cases.
- This stage does not add market data for same-day price-move questions.
- Stage 2 will clean up limited-answer safety wording that still exposes implementation details.
