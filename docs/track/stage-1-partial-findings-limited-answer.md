# Stage 1: Partial Findings Limited Answer

Status: completed

Completed on: 2026-05-24

Plan: `docs/plans/useful-answer-recovery-stages/stage-1-partial-findings-limited-answer-plan.md`

## Implemented Scope

- Added a partial limited-answer builder that emits cited factual findings when retrieved evidence
  exists but is insufficient for a completed answer.
- Routed insufficient-evidence stops through the partial findings path when the evidence is present
  and not blocked by provider failure, timeframe mismatch, or entity mismatch.
- Preserved hard limited answers for zero-evidence and hard-blocked cases.
- Added metadata for `limited_route`, partial finding count, selected evidence IDs, limited reason,
  and evidence-window start/end.
- Added unit and integration coverage for cited partial findings and hard limited behavior.

## Exit Criteria Status

| Exit criterion | Status |
| --- | --- |
| A limited run with some relevant evidence returns cited partial findings | Done |
| A limited run with zero evidence remains short and explicit about missing evidence | Done |
| The final answer identifies found facts, missing coverage, and limited-answer reason | Done |
| Citations in partial findings resolve to existing evidence | Done |
| Tests cover partial limited answer and hard limited answer paths | Done |

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_template_answer_generator.py tests/integration/test_agentic_evidence_sufficiency.py tests/integration/test_news_proof_slice.py tests/integration/test_agent_action_trace.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Results:

- targeted pytest: 14 passed.
- full pytest: 139 passed, 2 skipped.
- ruff: all checks passed.

## Behavior Check

The narrow Tesla fixture now returns a limited answer with partial findings:

```text
What I found:
- 2026-05-20: Tesla shares fell after delivery commentary...
- 2026-05-20: market coverage said electric vehicle pricing concerns...

Evidence window:
- Cited evidence spans 2026-05-20 to 2026-05-20.

What is missing:
- retrieved evidence is too concentrated to explain the requested period.
```

## Deferred Work

- Stage 2 still needs gap-aware follow-up queries; search-more can still be too generic.
- Stage 3 still needs usefulness routing for blank, thin, or generic outputs.
- Stage 4 still needs regression report fields for useful-partial versus hard-limited routes.
