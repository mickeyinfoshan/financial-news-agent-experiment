# Agentic Research Loop Stage 4 Audit: Self-Evaluation To Repair Action

Status: passed

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/agentic-research-loop/stages/stage-4-self-evaluation-to-repair-action-plan.md`](../completed/agentic-research-loop/stages/stage-4-self-evaluation-to-repair-action-plan.md)
- Track: [`../completed/agentic-research-loop/tracks/stage-4-self-evaluation-to-repair-action.md`](../completed/agentic-research-loop/tracks/stage-4-self-evaluation-to-repair-action.md)
- Stage commit: `1f7523c feat(stage-4): convert evaluation into repair actions`

## Result

Agentic Research Loop Stage 4 passed. The implementation turned answer evaluation into explicit
actions with reasons, repair instructions, suggested queries, and failed checks; the orchestrator
then enforces those actions with a bounded repair/search-more loop rather than treating evaluation
as passive scoring.

## Implement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Add evaluation result with action, reason, suggested queries, and repair instructions | Passed | `AnswerEvaluationDecision` includes `action`, `reason`, `repair_instructions`, `suggested_queries`, and `failed_checks`. |
| Support `pass`, `fix`, `redo`, `search_more`, and `limited` | Passed | `AnswerEvaluationAction` defines all five actions; `evaluate_answer_quality` can return each action from deterministic conditions. |
| Run evaluation after answer generation | Passed | `choose_next_action` routes from `GENERATE_ANSWER` or `REPAIR_ANSWER` to `EVALUATE_ANSWER`; `_evaluate_answer` records the decision. |
| Let orchestrator execute one repair or search-more cycle | Passed | `choose_next_action` routes `FIX` and `REDO` to `REPAIR_ANSWER`, routes `SEARCH_MORE` to `SEARCH_MORE`, and returns limited after the repair budget is used. |
| Keep repair budget small | Passed | `AgentTraceBuilder.repair_count` is incremented once and `choose_next_action` returns limited when `repair_count` is no longer zero. |
| Preserve deterministic checks as hard gates | Passed | `_evaluate_answer` calls `run_deterministic_checks`; `_apply_quality_gate` downgrades failed final answers to limited. |

## Do Not Implement Checks

| Forbidden scope | Result |
|---|---:|
| Claim-level verification | Not found. |
| Unbounded retry | Not found; repair count limits the loop. |
| Let evaluator decide final status without code enforcement | Not found; `choose_next_action`, `_repair_answer`, `_search_more`, `_return_limited`, and `_stop_completed` enforce decisions. |
| Numeric score as only decision signal | Not found; decisions are action enums with reasons. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| Low-quality answers can trigger fix, redo, search-more, or limited | Passed | `evaluate_answer_quality` returns `FIX` for missing safety caveat, `REDO` for failed deterministic checks, `SEARCH_MORE` for evidence-limited answers, and `LIMITED` for unsafe or unrecoverable answers. |
| Action selected by evaluation is visible in metadata | Passed | `_evaluate_answer` records `answer_action`, `answer_reason`, `failed_checks`, and `repair_instructions` in trace observation metadata. |
| Orchestrator executes selected action within budget | Passed | `_repair_answer` handles `FIX` and regeneration paths; `_search_more` runs retrieval; terminal limited and completed actions are enforced by `choose_next_action`. |
| Tests cover pass, fix, search-more, and limited evaluation paths | Passed | `tests/unit/test_agent_evaluation_policy.py` covers pass, fix, search-more, and limited; `tests/integration/test_agent_repair_actions.py` covers fix execution and search-more execution. |

## Deviation Notes

No deviation found.
