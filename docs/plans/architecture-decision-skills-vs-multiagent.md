# Architecture Decision: Lean Pipeline Before Skills or Multi-Agent

Status: draft

Reviewed on: 2026-05-21

## Context

The project needs traceable financial news answers. The earlier plan decomposed the system into many skills, graph nodes, adapters, and future multi-agent roles.

That decomposition is plausible later, but it is too heavy for the first implementation pass.

## Decision

Start with a lean pipeline:

```text
question
  -> retrieve news
  -> normalize evidence
  -> generate answer and claim map
  -> validate citations and safety
  -> final or limited answer
```

Use ordinary modules and Pydantic contracts. Do not create a full skill layer or multi-agent system for MVP.

## What Remains Useful

Keep these ideas:

- evidence records,
- answer claims,
- citations,
- deterministic safety checks,
- provider-neutral news adapter,
- optional market data client.

## What Is Deferred

Defer:

- separate QueryPlanningSkill,
- separate EntityResolutionSkill,
- separate EvidenceSynthesisSkill,
- separate ImpactAnalysisSkill,
- EvidenceAuditSkill as an LLM skill,
- AnswerCriticSkill as an LLM skill,
- LangGraph node boundaries,
- multi-agent research roles.

These can be introduced when the pipeline becomes hard to test, extend, or debug.

## Reintroduction Criteria

Add skill boundaries when:

- the same capability is reused in multiple flows,
- unit testing a capability separately would remove real complexity,
- multiple implementations are needed,
- the module has stabilized enough that its request/response contract is not churn.

Add LangGraph when:

- repair loops become active,
- retrieval branches become conditional and difficult to follow,
- run traces are needed to debug state transitions.

Add multi-agent research only when:

- single-pipeline retrieval misses important perspectives,
- independent critique measurably improves answers,
- cost and latency budgets can absorb the extra work.
