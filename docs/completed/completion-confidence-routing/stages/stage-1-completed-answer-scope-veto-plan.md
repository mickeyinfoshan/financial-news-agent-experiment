# Stage 1: Completed Answer Scope Veto Plan

Status: draft

Iteration: `completion-confidence-routing`

## Goal

Prevent answers that admit unsupported premise, missing verification, or insufficient explanatory
scope from stopping as `completed`.

## Implement

- Broaden the existing completed-answer scope-failure check with generic premise and verification
  language from the live harness failure.
- Keep the check scoped to `AgentStatus.COMPLETED` so limited answers can honestly disclose missing
  evidence.
- Add unit coverage for phrases such as "does not show", "cannot support a complete explanation",
  and "does not verify".
- Add or update an orchestrator integration test that reproduces the renewable-style false
  completion and confirms the final route is limited, not `stop_completed`.

## Suggested files

- `src/financial_news_agent/evaluation/checks.py`
- `tests/unit/test_answer_quality_checks.py`
- `tests/integration/test_agentic_orchestrator.py`
- `docs/track/stage-1-completed-answer-scope-veto.md`

## Do not implement

- Do not add a semantic LLM verifier.
- Do not special-case renewable energy.
- Do not change source provider routing.
- Do not demote completed answers merely for ordinary caveats or uncertainty.

## Exit criteria

- Scope-failure phrase tests pass.
- Renewable-style completed output is demoted before `stop_completed`.
- Focused integration tests pass.
- Ruff passes.
