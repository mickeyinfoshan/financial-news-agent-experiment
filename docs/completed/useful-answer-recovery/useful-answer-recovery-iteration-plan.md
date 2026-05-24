# Useful Answer Recovery Iteration Plan

Status: active

Branch: `codex/useful-answer-recovery`

Created on: 2026-05-24

Related task: `docs/tasks/goal.md`

## Goal

Turn the current agentic research loop from a mostly safe gatekeeper into a useful financial-news
assistant.

The completed agentic research loop can now plan, search, evaluate evidence, search more, repair,
and return limited. The remaining product failure is that weak evidence often produces a nearly
empty limited answer, and search-more does not reliably change the research strategy.

This iteration optimizes for user-visible answer value:

```text
weak evidence -> explain what was found -> identify what is missing -> search differently
             -> if still weak, return a useful partial cited answer instead of a blank refusal
```

## Architecture Direction

Keep the existing lightweight orchestrator. Do not introduce LangGraph, a broad multi-agent
framework, or claim-level verification.

Add three behavior capabilities around the existing loop:

- partial findings: limited answers should include cited facts already found, evidence-window
  boundaries, missing information, and why the answer cannot be completed,
- gap-aware search-more: follow-up retrieval should be driven by the observed gap, not by a generic
  query rewrite,
- answer usefulness evaluation: completed and limited outputs should be judged on whether they
  deliver the original product promise: what happened, storyline, cautious future impact, evidence
  caveats, and cited support.

## Non-Goals

- Do not implement claim-level verification, claim extraction, entailment scoring, or a
  claim-source support matrix.
- Do not add LangGraph or complex multi-agent roles.
- Do not hardcode company- or industry-specific facet taxonomies.
- Do not add new live data providers in this iteration.
- Do not build a large benchmark platform.
- Do not remove `pipeline.py` as an architectural goal.
- Do not turn limited answers into generic educational frameworks without cited findings.

## Definition Of Done

- Limited answers include useful partial findings when any relevant evidence exists.
- Limited answers clearly distinguish found facts, missing coverage, and the reason for not
  completing the answer.
- Search-more actions use gap-specific follow-up queries and record the gap they are trying to
  resolve.
- The agent can choose between complete answer, useful partial answer, further search, repair, and
  hard limited answer.
- Thin headline summaries and blank refusal templates fail usefulness checks.
- Regression reports expose whether a run was completed, useful-partial, searched-more, repaired,
  or hard-limited.
- Offline tests remain deterministic, and live smoke output can be inspected without leaking
  provider credentials.

## Success Standard

The next iteration is successful only if the user-facing answer is more useful. Passing tests,
recording trace fields, or adding contracts is not enough unless the output improves.

The expected behavior is:

- if evidence is sufficient, answer with a cited storyline and cautious future-impact analysis,
- if evidence is partial, answer with cited partial findings plus explicit gaps,
- if evidence is absent, say so briefly and name the concrete retrieval failure or missing source
  type,
- if search-more runs, it must try a meaningfully different query or scope.

## Risks

- Partial answers can become unsupported generic analysis if they are not restricted to cited
  findings.
- Gap-aware search can become overdesigned if it tries to solve industry coverage perfectly.
- Answer usefulness checks can become another passive score unless they drive a routing decision.
- Live provider limitations may still prevent good industry coverage; the agent must expose this
  honestly instead of pretending the topic was answered.
