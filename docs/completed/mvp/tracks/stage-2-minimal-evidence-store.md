# Stage 2 Track: Minimal Evidence Store

Status: implemented

Updated on: 2026-05-21

## Scope

This track implements the minimal persistence stage from
`docs/completed/mvp/staged-execution-plan.md`: persist only the auditable final chain from a
proof-slice run. The store intentionally uses three tables and keeps list-like structures in JSON
columns.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Add `runs` table | Done | `src/financial_news_agent/storage/schema.py` |
| Add `evidence_items` table | Done | `src/financial_news_agent/storage/schema.py` |
| Add `answer_outputs` table | Done | `src/financial_news_agent/storage/schema.py` |
| Add repository methods to save and load a run bundle | Done | `src/financial_news_agent/storage/sqlite.py` |
| Add optional run artifact JSON | Done | `SQLiteRunRepository.save_run_bundle` |
| Add storage unit tests | Done | `tests/unit/test_storage.py` |
| Add persisted proof-slice integration tests | Done | `tests/integration/test_persisted_run_bundle.py` |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| A completed smoke run can be saved and reloaded | Verified | `test_completed_smoke_run_can_be_saved_and_reloaded` passed. |
| Reloaded citations still resolve to reloaded evidence | Verified | `test_reloaded_citations_resolve_to_reloaded_evidence` passed. |
| Run artifact contains debug context without changing table count | Verified | Artifact assertions passed and the table set stayed at three MVP tables. |
| Schema can be recreated from scratch in tests | Verified | `test_schema_can_be_recreated_from_scratch` passed. |

## Verification

Commands run on 2026-05-21:

```text
uv --cache-dir .uv-cache run --extra dev python -c 'from financial_news_agent.storage import SQLiteRunRepository; print(SQLiteRunRepository.__name__)'
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Results:

- import check printed `SQLiteRunRepository`,
- pytest: 16 passed,
- ruff: all checks passed.

## Deferred

Stage 2 intentionally does not add separate tables for source queries, provider calls, normalized
claims, timeline events, impact assessments, draft answers, audits, evaluations, or warnings.
