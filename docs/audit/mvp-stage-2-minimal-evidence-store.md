# MVP Stage 2 Audit: Minimal Evidence Store

Status: passed

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/mvp/staged-execution-plan.md`](../completed/mvp/staged-execution-plan.md)
- Track: [`../completed/mvp/tracks/stage-2-minimal-evidence-store.md`](../completed/mvp/tracks/stage-2-minimal-evidence-store.md)
- Stage commit: `1015095 Implement stage 2 minimal evidence store`

## Result

MVP Stage 2 passed. The implementation adds the planned minimal three-table store and does not add
the separate tables explicitly deferred by the stage plan.

## Plan Requirement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Add `runs` table | Passed | `git show 1015095:src/financial_news_agent/storage/schema.py` creates `runs`. |
| Add `evidence_items` table | Passed | `storage/schema.py` creates `evidence_items`. |
| Add `answer_outputs` table | Passed | `storage/schema.py` creates `answer_outputs`. |
| Add repository methods to save and load a run bundle | Passed | `SQLiteRunRepository` defines `save_run_bundle` and `load_run_bundle`. |
| Add optional run artifact JSON for debug details | Passed | `SQLiteRunRepository._write_artifact` writes optional artifact JSON. |
| Completed smoke run can be saved and reloaded | Passed | `tests/integration/test_persisted_run_bundle.py` has `test_completed_smoke_run_can_be_saved_and_reloaded`. |
| Reloaded citations still resolve to reloaded evidence | Passed | `test_reloaded_citations_resolve_to_reloaded_evidence` checks citations against reloaded evidence IDs. |
| Run artifact contains debug context without changing table count | Passed | Integration test reads the artifact payload and asserts table names remain `answer_outputs`, `evidence_items`, `runs`. |
| Schema can be recreated from scratch in tests | Passed | `tests/integration/test_persisted_run_bundle.py` has `test_schema_can_be_recreated_from_scratch`. |

## Do Not Implement Checks

| Forbidden separate table | Result |
|---|---:|
| Source queries | Not found; schema only lists `runs`, `evidence_items`, and `answer_outputs`. |
| Provider calls | Not found; schema only lists `runs`, `evidence_items`, and `answer_outputs`. |
| Normalized claims | Not found as a table; claims are stored in `claims_json` under `answer_outputs`. |
| Timeline events | Not found. |
| Impact assessments | Not found. |
| Draft answers | Not found. |
| Audits | Not found. |
| Evaluations | Not found as a table; evaluation data is stored as JSON in `answer_outputs`. |
| Warnings | Not found as a table; warnings are stored as JSON in `answer_outputs`. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| Completed smoke run can be saved and reloaded | Passed | `test_completed_smoke_run_can_be_saved_and_reloaded` saves a completed `AgentResult` and asserts the reloaded result equals the original. |
| Reloaded citations still resolve to reloaded evidence | Passed | `test_reloaded_citations_resolve_to_reloaded_evidence` checks citation and claim evidence IDs against reloaded evidence IDs. |
| Run artifact contains debug context without changing table count | Passed | The integration test reads the artifact JSON and asserts table names are exactly `answer_outputs`, `evidence_items`, and `runs`. |
| Schema can be recreated from scratch in tests | Passed | `test_schema_can_be_recreated_from_scratch` creates a nested DB and asserts exactly 3 non-SQLite tables. |

## Deviation Notes

No deviation found.
