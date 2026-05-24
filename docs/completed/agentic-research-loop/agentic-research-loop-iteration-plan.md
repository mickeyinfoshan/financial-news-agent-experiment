# Agentic Research Loop Iteration Plan

Status: completed

Created on: 2026-05-23

Related task: `docs/tasks/goal.md`

## Current Baseline

The repository already has an LLM-planned, traceable financial-news pipeline:

- question planning is LLM-driven by default,
- answer generation defaults to the LLM path with template fallback available,
- news and optional market-data evidence are normalized into citeable `EvidenceItem` records,
- deterministic citation and safety checks guard the final answer,
- the regression harness covers fixture-backed company, industry, market-move, and safety cases.

That baseline is useful, but it is not yet a true agentic system. It mostly executes one planned
path. This iteration adds the missing agentic loop: action selection, observation, sufficiency
judgment, self-evaluation, repair, and explicit stop reasons.

## Goal

Upgrade the current fixed pipeline into a minimal agentic research loop:

```text
plan -> act -> observe -> evaluate -> repair/stop
```

The goal is not to rename the pipeline or add a large multi-agent framework. The goal is to make
the system behave like an agent: it should plan research, take actions, observe evidence and
warnings, judge whether the answer is good enough, repair once when useful, and stop with either a
cited answer or a limited answer.

## Target Flow

```text
question
  -> create research plan
  -> choose next action
  -> execute retrieval / market data / answer generation
  -> observe evidence and warnings
  -> evaluate sufficiency and answer quality
  -> repair once or stop
  -> return cited answer / limited answer
```

## Architecture Direction

Build a lightweight orchestrator before considering LangGraph or complex multi-agent boundaries.
The orchestrator may reuse existing planner, adapter, evidence, answer-generation, quality-check,
and persistence contracts, but it must add a real decision loop.

The first useful behavior change is:

- evidence insufficiency can trigger another search or a limited answer,
- answer evaluation can trigger repair, search-more, redo, or stop,
- final status reflects whether the task was actually answered, not just whether citation mechanics
  passed.

## Stages

1. Agent State And Action Contract.
2. Minimal Agent Orchestrator.
3. Evidence Sufficiency Decision.
4. Self-Evaluation To Repair Action.
5. Storyline And Impact As Agent Outputs.
6. Trace, Regression Harness, And Iteration Closeout.

## Iteration Mechanics

Follow `docs/rules/iteration-development-framework.md` during implementation:

- Keep this work on `codex/agentic-research-loop`.
- Complete each implemented stage with one stage commit using `feat(stage-<number>): <summary>`.
- Create or update a matching `docs/track/stage-<number>-<stage-name>.md` file in the same commit
  as each implemented stage.
- When all stages are complete, write a completion summary and archive the package under
  `docs/completed/agentic-research-loop/`.
- After archiving, reset active references in `docs/plans/`, `docs/track/`, and `docs/summary/`
  so they are ready for the next iteration.

## Non-Goals

- Do not add LangGraph in this iteration.
- Do not introduce complex multi-agent roles.
- Do not implement claim-level verification, claim extraction, semantic entailment scoring, or a
  claim-source support matrix.
- Do not build a hardcoded industry facet taxonomy.
- Do not prioritize removing `pipeline.py` as an architectural goal.
- Do not add KMS, filings, analyst estimates, vector search, or UI work.

## Definition Of Done

- The runtime has a bounded action loop with explicit state, actions, observations, evaluations,
  and stop reasons.
- The agent can choose at least: search news, generate answer, evaluate answer, repair answer,
  search more, return limited, and stop completed.
- Evidence insufficiency can prevent `completed` even when citation mechanics pass.
- Answer quality evaluation can produce a concrete action instead of only a score or warning.
- Final answers include storyline and cautious future-impact analysis when sufficient evidence
  exists.
- Regression output records action sequence, decision reason, evaluation result, and final status.
- Fixture and offline tests remain deterministic.
- Stage track records exist for every implemented stage.
- The completed iteration is summarized and archived under `docs/completed/agentic-research-loop/`.

## Acceptance Smoke Checks

Use a small mix of company and industry questions as behavior checks during the iteration. The
checks should confirm that the agent can notice weak evidence, take another action when useful, and
avoid returning `completed` just because citation mechanics passed.

## Risks

- Stage 1 can become type-only work unless every contract is tied to an observable action sequence.
- Wrapping the existing pipeline without `choose_next_action` would preserve the same failure mode.
- A broad coverage model can become overdesigned; the first sufficiency checks should stay small
  and behavior-driven.
- Storyline and future-impact requirements must not be postponed so long that the loop becomes
  mechanically agentic but still unhelpful to users.
