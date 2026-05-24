# Agentic Research Loop Stage 2 Audit: Minimal Agent Orchestrator

Status: passed

Audited on: 2026-05-24

## Scope

- Plan: [`../completed/agentic-research-loop/stages/stage-2-minimal-agent-orchestrator-plan.md`](../completed/agentic-research-loop/stages/stage-2-minimal-agent-orchestrator-plan.md)
- Track: [`../completed/agentic-research-loop/tracks/stage-2-minimal-agent-orchestrator.md`](../completed/agentic-research-loop/tracks/stage-2-minimal-agent-orchestrator.md)
- Stage commit: `07ec7d5 feat(stage-2): add minimal agent orchestrator`

## Result

Agentic Research Loop Stage 2 passed. The public runtime moved through a bounded orchestrator with
an explicit `choose_next_action(state)` decision point while preserving the existing planner,
retrieval, market-data, answer-generation, and deterministic-check boundaries.

## Implement Checks

| Plan requirement | Result | Evidence |
|---|---:|---|
| Add a lightweight orchestrator with a maximum step count | Passed | `AgentOrchestrator` defines `max_steps` with `DEFAULT_MAX_AGENT_STEPS = 12` and returns limited on max-step exhaustion. |
| Add `choose_next_action(state)` as the runtime decision point | Passed | `src/financial_news_agent/agent/orchestrator.py` defines `choose_next_action`; `AgentOrchestrator.run` calls it for each loop step. |
| Support search news, market data, answer generation, answer evaluation, limited, and completed actions | Passed | `AgentOrchestrator.run` dispatches create plan, search news, fetch market data, evaluate evidence, generate answer, evaluate answer, return limited, and stop completed. |
| Include repair/search-more action surface without full retry policy | Passed | Stage 2's orchestrator recognized `REPAIR_ANSWER` and `SEARCH_MORE` as terminal limited fallback actions; later stages add actual execution. |
| Reuse existing config, planner, adapters, answer generator, and deterministic checks | Passed | `AgentOrchestrator` receives `AgentConfig`, `QuestionPlanner`, `NewsAdapter`, `MarketDataClient`, and `AnswerGenerator`, and calls `run_deterministic_checks`. |
| Preserve fixture-backed deterministic paths | Passed | `pipeline.py` keeps the stable public entrypoints and constructs fixture-backed adapters from `AgentConfig`. |

## Do Not Implement Checks

| Forbidden scope | Result |
|---|---:|
| Role classes | Not found; one `AgentOrchestrator` coordinates the loop. |
| Parallel retrieval | Not found. |
| Full evaluator retry policy | Not found in the Stage 2 commit; repair/search-more were recognized but returned limited. |
| Delete old public entrypoint | Not found; `run_financial_news_answer` and async variant remain. |

## Exit Criteria Evidence

| Exit criterion | Result | Direct evidence |
|---|---:|---|
| Public runtime executes through the orchestrator | Passed | `pipeline.py` constructs and calls `AgentOrchestrator`; `test_public_runtime_executes_through_bounded_orchestrator` asserts orchestrator trace output. |
| Orchestrator records action sequence and observations | Passed | Every action method records a trace action and observation through `AgentTraceBuilder`. |
| Existing fixture and fake-LLM paths remain deterministic | Passed | Stage track records targeted fixture coverage; integration tests still inject deterministic fixture planner/generator paths. |
| Loop stops deterministically on max steps, completed answer, or limited answer | Passed | `run` returns limited on max steps, `_stop_completed` records `completed`, and `_return_limited` records terminal limited stop reasons. |

## Deviation Notes

Stage 2 intentionally provided only stage-scoped repair/search-more action handling. Actual repair
and search-more execution was deferred to Stage 4, matching the Stage 2 `Do not implement` limit on
full evaluator retry policy.
