# Stage 2: Gap-Aware Search More

Status: completed

Completed on: 2026-05-24

Plan: `docs/plans/useful-answer-recovery-stages/stage-2-gap-aware-search-more-plan.md`

## Implemented Scope

- Added generic evidence-gap reasons for low evidence count, narrow evidence windows,
  entity/ticker mismatch, and provider-incomplete cases.
- Made sufficiency search-more decisions include `gap_reason`, `suggested_query`, and
  `search_attempts` metadata.
- Generated follow-up queries from the gap reason instead of using a single generic
  `recent financial news` query.
- Recorded `gap_reason` and `follow_up_query` in search-more action and observation metadata.
- Avoided broad financial query terms when the planner has no clear entity or ticker, preventing
  unrelated evidence from being pulled into partial answers.

## Exit Criteria Status

| Exit criterion | Status |
| --- | --- |
| Search-more queries differ from the first query when the gap reason calls for a different scope | Done |
| Evidence-window gaps trigger a query or request that tries to broaden the time coverage | Done |
| Low-count gaps trigger a query or request that broadens terms without losing the target entity | Done |
| Search-more observations record the gap reason and follow-up query | Done |
| Tests prove repeated generic search-more is not the default behavior | Done |

## Verification

```text
uv --cache-dir .uv-cache run --extra dev pytest tests/unit/test_evidence_sufficiency.py tests/integration/test_agentic_evidence_sufficiency.py tests/integration/test_agent_action_trace.py tests/unit/test_regression_harness_unit.py
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Results:

- targeted pytest: 15 passed.
- full pytest: 139 passed, 2 skipped.
- ruff: all checks passed.

## Behavior Check

- A narrow evidence-window gap now records `gap_reason = narrow_evidence_window` and uses a
  follow-up query containing the requested period.
- A low evidence-count gap with a clear ticker preserves the target entity/ticker while broadening
  terms.
- A low evidence-count gap without a clear entity avoids broad financial terms that could retrieve
  unrelated fixture evidence.

## Deferred Work

- Stage 3 still needs usefulness routing for blank, thin, generic, or overly self-limiting answers.
- Stage 4 still needs regression report fields that distinguish useful-partial from hard-limited
  routes.
