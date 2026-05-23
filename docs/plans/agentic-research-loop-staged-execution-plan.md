# Agentic Research Loop Staged Execution Plan

Status: active

## Stages

| Stage | Plan | Outcome |
| --- | --- | --- |
| 1 | [Agent State And Action Contract](agentic-research-loop-stages/stage-1-agent-state-and-action-contract-plan.md) | Define minimal state, action, observation, and stop-reason contracts |
| 2 | [Minimal Agent Orchestrator](agentic-research-loop-stages/stage-2-minimal-agent-orchestrator-plan.md) | Add a bounded research loop around existing capabilities |
| 3 | [Evidence Sufficiency Decision](agentic-research-loop-stages/stage-3-evidence-sufficiency-decision-plan.md) | Decide when evidence is insufficient and trigger search-more or limited |
| 4 | [Self-Evaluation To Repair Action](agentic-research-loop-stages/stage-4-self-evaluation-to-repair-action-plan.md) | Convert evaluation into pass, fix, redo, search-more, or limited actions |
| 5 | [Storyline And Impact As Agent Outputs](agentic-research-loop-stages/stage-5-storyline-and-impact-as-agent-outputs-plan.md) | Require useful storyline and cautious future-impact analysis in final answers |
| 6 | [Trace And Regression Harness](agentic-research-loop-stages/stage-6-trace-and-regression-harness-plan.md) | Record action sequence, decisions, evaluation, final status, and close out the iteration |

## Execution Notes

This iteration intentionally favors behavior over architecture. Do not start by deleting
`pipeline.py`, splitting specialist roles, or adding tracing infrastructure. The first meaningful
milestone is a bounded loop that can take another action after observing weak evidence or a weak
answer.

Each implemented stage should produce its matching track file under `docs/track/` and one stage
completion commit. Stage 6 also closes the package with a completion summary and archive under
`docs/completed/agentic-research-loop/`.
