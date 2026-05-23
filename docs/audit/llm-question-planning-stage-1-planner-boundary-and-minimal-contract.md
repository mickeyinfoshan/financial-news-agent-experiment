# LLM Question Planning Stage 1 Audit: Planner Boundary And Minimal Contract

Status: partial

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/llm-question-planning/stages/stage-1-planner-boundary-and-minimal-contract-plan.md`](../completed/llm-question-planning/stages/stage-1-planner-boundary-and-minimal-contract-plan.md)
- Track: [`../completed/llm-question-planning/tracks/stage-1-planner-boundary-and-minimal-contract.md`](../completed/llm-question-planning/tracks/stage-1-planner-boundary-and-minimal-contract.md)
- Stage commit: `a536964 feat(stage-1): add question planner boundary`

## Result

LLM Question Planning Stage 1 is partial. The planning package, extracted `QuestionPlan`,
`QuestionPlanner` protocol, transitional planner, and pipeline injection path are implemented, but
the stage plan also required unit tests for the planner injection path and the stage commit only
adds tests for the transitional planner/model behavior.

## Implement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Add a small planning package | Passed | `src/financial_news_agent/planning/` is added with `README.md`, `__init__.py`, `base.py`, `models.py`, and `transitional.py`. |
| Move `QuestionPlan` out of `pipeline.py` | Passed | `QuestionPlan` is removed from `pipeline.py` and added in `planning/models.py`. |
| Add a `QuestionPlanner` protocol or base class with one async planning method | Passed | `planning/base.py` defines `QuestionPlanner.plan(self, question, *, as_of)` as an async protocol method. |
| Extend minimal plan fields with `search_query`, `days`, `needs_market_data`, and `planning_warnings` | Passed | `planning/models.py` defines all four fields on `QuestionPlan`. |
| Update the pipeline to accept an injected planner | Passed | `run_financial_news_answer` and `run_financial_news_answer_async` accept `planner`; the async path calls `await planner.plan(...)`. |
| Preserve current behavior through a clearly named transitional planner | Passed | `TransitionalQuestionPlanner` and `plan_question_transitionally` preserve the prior hard-coded Nvidia/date/advice-guard behavior. |
| Add unit tests for the plan model and planner injection path | Partial | `tests/unit/test_question_planning_models.py` tests transitional model behavior, but no test in the stage commit directly injects a custom planner through the pipeline. |

## Do Not Implement Checks

| Forbidden scope | Result |
|---|---:|
| Add an LLM prompt yet | Not found. |
| Add a planner provider config switch | Not found. |
| Introduce a broad `ResearchPlan` | Not found; the model remains `QuestionPlan`. |
| Add industry synthesis or impact analysis | Not found. |
| Change storage tables | Not found; no storage files changed. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| The pipeline can consume an injected planner | Passed | `pipeline.py` exposes `planner` parameters and uses `await planner.plan(...)` before building the news search request. |
| `QuestionPlan` no longer lives only inside `pipeline.py` | Passed | `QuestionPlan` is defined in `planning/models.py` and imported by `pipeline.py`. |
| Existing proof-slice behavior is preserved during the migration stage | Passed | `TransitionalQuestionPlanner` keeps the old Nvidia ticker, time-window, minimum-evidence, and investment-advice detection logic; `plan_question` remains as a compatibility wrapper. |
| New planning package has a README | Passed | `src/financial_news_agent/planning/README.md` exists and describes the planning boundary. |
| Full pytest and ruff checks pass | Not evidenced | The track records historical pytest/ruff results, but this audit did not use reruns as pass evidence. |

## Deviation Notes

- Missing direct unit-test evidence for the planner injection path. The implementation accepts an
  injected planner, but the stage commit does not add a test that passes a custom planner through
  `run_financial_news_answer` or `run_financial_news_answer_async`.

## Iteration Impact Assessment

Impact on continued iteration: low, not a current blocker.

The missing evidence is a stage-level test gap, not a missing runtime boundary. The pipeline
injection path exists in the implementation, and later stages add direct integration coverage via
`test_pipeline_can_use_injected_llm_question_planner`. Current integration and harness paths also
use explicit planner injection in multiple places.

Residual risk: future planner or orchestrator refactors should keep a direct injected-planner test
near the pipeline boundary. Without that guard, the system could accidentally drift back toward a
default-only planner path while higher-level tests still pass through narrower fixtures.
