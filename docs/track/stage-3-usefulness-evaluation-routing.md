# Stage 3: Usefulness Evaluation Routing

Status: completed

Completed on: 2026-05-24

Plan: `docs/plans/useful-answer-recovery-stages/stage-3-usefulness-evaluation-routing-plan.md`

## Implemented Scope

- Added deterministic usefulness checks for completed answers that have evidence but no inline
  citations.
- Added a deterministic check that fails completed answers that admit the requested scope is not
  covered.
- Updated answer evaluation so limited answers with available evidence but no cited findings are
  routed to redo once instead of passing through as blank limited output.
- Preserved hard limited routing for safety and provider/planning failures.
- Added unit and integration tests for usefulness checks, redo routing, hard-limited preservation,
  and existing repair/search-more behavior.

## Exit Criteria Status

| Exit criterion | Status |
| --- | --- |
| Blank limited answers fail usefulness when relevant evidence exists | Done |
| Generic uncited frameworks fail usefulness for evidence-backed financial-news questions | Done |
| Completed answers still require storyline and cautious future-impact analysis when appropriate | Done |
| Evaluation action is visible in metadata and changes the final route | Done |
| Tests cover pass, repair, useful-partial, search-more, and hard-limited outcomes | Done |

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_answer_quality_checks.py tests/unit/test_agent_evaluation_policy.py tests/integration/test_llm_answer_path_fake.py tests/integration/test_agent_repair_actions.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Results:

- targeted pytest: 17 passed.
- full pytest: 143 passed, 2 skipped.
- ruff: all checks passed.

## Behavior Check

- Completed answers with available evidence but no inline evidence markers now fail deterministic
  usefulness checks.
- Completed answers that say the evidence does not cover the requested scope now fail deterministic
  usefulness checks instead of passing as completed.
- Limited answers with available evidence but no cited findings now request redo once unless a hard
  safety/provider/planning warning requires hard limited output.

## Deferred Work

- Stage 4 still needs regression report fields for completed/useful-partial/hard-limited routes.
- This stage still avoids LLM-as-judge and claim-level verification by design.
