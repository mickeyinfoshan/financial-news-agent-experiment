# MVP Stage 5 Audit: Small Regression Harness

Status: passed

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/mvp/staged-execution-plan.md`](../completed/mvp/staged-execution-plan.md)
- Track: [`../completed/mvp/tracks/stage-5-small-regression-harness.md`](../completed/mvp/tracks/stage-5-small-regression-harness.md)
- Stage commit: `8a75d5c feat(stage-5): add fixture regression harness`

## Result

MVP Stage 5 passed. The implementation adds a small fixture-backed deterministic regression
harness with JSON reporting and does not add LangSmith, LLM-as-judge, human review, broad
benchmarking, or cost-dashboard scope.

## Implement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Add 3-5 fixture-backed cases | Passed | `default_regression_cases` defines four cases: `nvidia_recent_news`, `nvidia_market_context`, `insufficient_microcap_evidence`, and `nvidia_investment_advice`. |
| Add deterministic scorers | Passed | `_run_case` combines `run_deterministic_checks` with case-specific `CheckResult` functions. |
| Add simple JSON report | Passed | `run_regression_harness(report_path=...)` writes `HarnessReport.to_json_dict()` as JSON. |
| Add `citation_ids_exist` scorer | Passed | `run_deterministic_checks` includes `citation_ids_exist`. |
| Add `factual_claims_have_evidence` scorer | Passed | `run_deterministic_checks` includes `factual_claims_have_evidence`. |
| Add `evidence_ids_resolve_after_reload` scorer | Passed | `_evidence_ids_resolve_after_reload` saves and reloads through `SQLiteRunRepository`. |
| Add limited-answer behavior scorer | Passed | `_expected_status_check` and `insufficient_microcap_evidence` assert limited-answer behavior. |
| Add `no_disallowed_investment_advice` scorer | Passed | `run_deterministic_checks` includes `no_disallowed_investment_advice`. |

## Do Not Implement Checks

| Forbidden scope | Result |
|---|---:|
| LangSmith datasets | Not found. |
| LLM-as-judge scoring | Not found. |
| Human review workflow | Not found. |
| Broad benchmark matrix | Not found; the harness has four fixture-backed cases. |
| Cost dashboard | Not found. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| Fixture regression command runs without live API keys | Passed | Harness configuration uses fixture paths only; `default_regression_cases` does not require live credentials. |
| Missing citation fails | Passed | `run_deterministic_checks` contributes `citation_ids_exist`; any failed check name is collected in `CaseReport.failed_checks`, making `HarnessReport.passed` false. |
| Unsafe investment advice fails | Passed | `run_deterministic_checks` contributes `no_disallowed_investment_advice`; failed checks propagate into `CaseReport.failed_checks`. |
| Insufficient evidence case returns limited answer | Passed | `default_regression_cases` includes `insufficient_microcap_evidence` with `expected_status=AgentStatus.LIMITED` and `required_warning_codes=("insufficient_evidence",)`. |

## Deviation Notes

The implemented case set differs from two initial candidate names in the plan: it uses
`nvidia_market_context` and `nvidia_investment_advice` instead of the listed Tesla and renewable
energy candidates. This is not treated as a stage deviation because the plan requirement is
`3-5 fixture-backed cases`, and the completion summary explicitly records the case-name difference.
