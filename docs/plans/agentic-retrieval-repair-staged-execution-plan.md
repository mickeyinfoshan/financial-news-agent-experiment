# Agentic Retrieval Repair Staged Execution Plan

Status: active

Created on: 2026-05-24

Iteration: `agentic-retrieval-repair`

## Stage Index

1. [Stage 1: Research Decision Contract](agentic-retrieval-repair-stages/stage-1-research-decision-contract-plan.md)
2. [Stage 2: Bounded Search-More Queue](agentic-retrieval-repair-stages/stage-2-bounded-search-more-queue-plan.md)
3. [Stage 3: General Industry Expansion](agentic-retrieval-repair-stages/stage-3-general-industry-expansion-plan.md)
4. [Stage 4: Completion Routing And Live Acceptance](agentic-retrieval-repair-stages/stage-4-completion-routing-and-live-acceptance-plan.md)

## Execution Notes

The stages are ordered so the action contract lands before behavior changes depend on it. Stage 1
creates the decision surface. Stage 2 makes retrieval repair actually execute multiple bounded
attempts. Stage 3 removes the current one-off industry expansion limitation. Stage 4 closes the loop
by making weak answer and evidence decisions control final status.

Do not run the full initiating goal harness after every stage unless the stage plan explicitly asks
for a focused smoke. The full harness returns after the iteration is complete, following
`docs/rules/iteration-development-framework.md` and `docs/rules/agent-harness-auto-loop.md`.

## Expected Commit Shape

- `feat(stage-1): add research decision contract`
- `feat(stage-2): execute bounded search more queue`
- `feat(stage-3): generalize industry expansion`
- `feat(stage-4): route completion through evidence and answer decisions`

Planning-only changes may be committed as:

- `docs: plan agentic retrieval repair iteration`
