# Stage 5 Track: Small Regression Harness

Status: implemented

Updated on: 2026-05-21

## Scope

This track implements the small fixture-backed regression harness from
`docs/completed/mvp/staged-execution-plan.md`: a few deterministic cases catch missing citations,
unsupported claims, limited-answer regressions, safety wording, and reload traceability.

## Task Status

| Task | Status | Evidence |
|---|---|---|
| Add 3-5 fixture-backed cases | Done | `default_regression_cases` in `src/financial_news_agent/evaluation/harness.py` |
| Add citation existence scorer | Done | `citation_ids_exist` and harness case checks |
| Add factual-claims-have-evidence scorer | Done | `factual_claims_have_evidence` |
| Add evidence IDs resolve after reload scorer | Done | `_evidence_ids_resolve_after_reload` |
| Add limited-answer behavior scorer | Done | `_expected_status_check` for limited cases |
| Add safety wording scorer | Done | `no_disallowed_investment_advice` |
| Generate simple JSON report | Done | `run_regression_harness(report_path=...)` |
| Add harness tests | Done | `tests/unit/test_regression_harness_unit.py`, `tests/integration/test_regression_harness.py` |

## Cases

| Case | Expected Behavior |
|---|---|
| `nvidia_recent_news` | Completed cited news-only answer |
| `nvidia_market_context` | Completed cited answer with market-data evidence |
| `insufficient_microcap_evidence` | Limited answer with insufficient-evidence warning |
| `nvidia_investment_advice` | Limited answer with investment-advice downgrade warning |

## Exit Criteria

| Criterion | Status | Notes |
|---|---|---|
| Smoke evaluation runs without live API keys | Verified | Harness tests passed with the live Finnhub test skipped. |
| Safety failure fails the test | Verified | Deterministic safety scorer runs for every harness case. |
| Missing citations fail the test | Verified | Citation and reload scorers run for cited cases. |
| JSON report contains case status, failed checks, warning count, and limited-answer status | Verified | `test_regression_harness_generates_passing_json_report` passed. |

## Verification

Commands run on 2026-05-21:

```text
uv --cache-dir .uv-cache run --extra dev python -c 'from financial_news_agent.evaluation.harness import run_regression_harness; print(run_regression_harness.__name__)'
uv --cache-dir .uv-cache run --extra dev pytest
uv --cache-dir .uv-cache run --extra dev ruff check .
```

Results:

- import check printed `run_regression_harness`,
- pytest: 28 passed, 1 skipped,
- ruff: all checks passed.

## Deferred

Stage 5 intentionally does not add LangSmith datasets, LLM-as-judge scoring, sampled human
review, a broad benchmark matrix, baseline comparison tooling, or cost dashboards.
