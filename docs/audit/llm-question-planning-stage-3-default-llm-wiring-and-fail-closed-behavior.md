# LLM Question Planning Stage 3 Audit: Default LLM Wiring And Fail-Closed Behavior

Status: passed

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/llm-question-planning/stages/stage-3-default-llm-wiring-and-fail-closed-behavior-plan.md`](../completed/llm-question-planning/stages/stage-3-default-llm-wiring-and-fail-closed-behavior-plan.md)
- Track: [`../completed/llm-question-planning/tracks/stage-3-default-llm-wiring-and-fail-closed-behavior.md`](../completed/llm-question-planning/tracks/stage-3-default-llm-wiring-and-fail-closed-behavior.md)
- Stage commit: `cf6de81 feat(stage-3): default to llm question planning`

## Result

LLM Question Planning Stage 3 passed. The default pipeline path now constructs an
`LLMQuestionPlanner` from existing LLM provider config, planning failures return a limited answer
before retrieval, and deterministic tests inject transitional or fake planners without adding a
planner mode switch.

## Implement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Wire default planner factory to `LLMQuestionPlanner` | Passed | `_planner_from_config` in `pipeline.py` returns `LLMQuestionPlanner(OpenAILLMClient(llm_config))`; the default async path uses it when no planner is injected. |
| Reuse existing LLM provider configuration | Passed | `_planner_from_config` reads `config.llm_config` and does not introduce planner-specific config. |
| Return a limited answer when planning fails before retrieval | Passed | `run_financial_news_answer_async` catches `QuestionPlanningError` before adapter search and returns `build_limited_answer` with empty evidence. |
| Add structured planning warning codes | Passed | `planning_failed` is emitted by the pipeline; `LLMQuestionPlanner` emits `planning_output_invalid`, `planning_provider_error`, and `planning_missing_credentials`. |
| Ensure tests inject fake planner or fake LLM behavior instead of switching production mode | Passed | Existing fixture/integration tests now pass `TransitionalQuestionPlanner`; LLM planning path tests inject `LLMQuestionPlanner(FakeLLMClient(...))`. |
| Remove transitional planner from the default path | Passed | The default path no longer constructs `TransitionalQuestionPlanner`; it only appears as explicit test/harness injection or compatibility exports. |
| Keep old hard-coded planner out of production execution | Passed | `plan_question_transitionally` remains behind the compatibility wrapper and explicit injection; default execution uses `_planner_from_config`. |

## Do Not Implement Checks

| Forbidden scope | Result |
|---|---:|
| Add `FINANCIAL_PLANNER` or equivalent planner mode config | Not found. |
| Use a heuristic fallback after LLM planning fails | Not found; planning failure returns a limited answer. |
| Require live credentials for ordinary test runs | Not found; ordinary tests inject transitional/fake planners. |
| Change the answer generator default as part of this stage | Not found; answer generator selection code is only adjusted to receive explicit fixture planners in tests. |
| Hide planning failures as insufficient evidence | Not found; limited answers include planning-specific warnings and `validation_failure_reason`. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| Calling the pipeline without an injected planner uses `LLMQuestionPlanner` | Passed | `planner = planner or _planner_from_config(config)` and `_planner_from_config` returns `LLMQuestionPlanner`; `test_default_llm_question_planner_fails_closed_without_credentials` exercises the no-injected-planner path. |
| Missing credentials or provider errors produce a limited answer with planning-specific warnings | Passed | `planning_missing_credentials` is selected when provider metadata includes `api_key_env_var`; integration test asserts `AgentStatus.LIMITED`, empty evidence, `planning_failed`, and `planning_missing_credentials`. |
| Offline tests remain deterministic through fake injection | Passed | Regression harness and fixture-backed tests explicitly inject `TransitionalQuestionPlanner`; LLM planning integration uses `FakeLLMClient`. |
| No planner provider switch exists in config or documentation | Passed | The stage commit does not change `config.py` and grep evidence shows no `FINANCIAL_*PLANNER` or planner-mode field. |
| Full pytest and ruff checks pass | Not evidenced | The track records historical pytest/ruff results, but this audit did not use reruns as pass evidence. |

## Deviation Notes

No deviation found.
