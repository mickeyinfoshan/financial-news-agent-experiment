# Agentic Retrieval Repair Iteration Plan

Status: active

Created on: 2026-05-24

Branch: `codex/agentic-retrieval-repair`

## Problem Summary

The latest live checks show that the current system is still not agentic enough, even after the LLM
answer prompt was improved.

- Apple improved after `llm_answer_v3`: the answer is now structured and readable, but it still
  depends on a small evidence set and does not actively broaden coverage when the initial evidence
  is thin.
- Meta returned `completed` from three Finnhub items while the semantic goal evaluator judged the
  answer `partial` with `weak_evidence_promoted`. This is the clearest runtime failure: the system
  has an evaluation signal, but the product path still treats a weak answer as complete.
- The baijiu sector question returned `limited` with no evidence after a shallow search path. It did
  not expand into representative companies, tickers, alternate English terms, or sector-specific
  search phrases before stopping.
- `SEARCH_MORE` exists, but it is not a real research policy. It usually executes one mechanical
  follow-up query, then either answers or stops. It does not manage a queue of candidate searches,
  coverage goals, or provider-specific repair attempts.
- Industry expansion is currently a narrow hardcoded renewable-energy special case. That does not
  generalize to other industries.
- The goal harness can now identify weak output semantically, but the runtime agent does not yet
  use a semantic or LLM-backed decision to choose between search more, partial answer, limited
  answer, repair, or completed stop.

The real issue is no longer "the prompt is bad" by itself. The bigger issue is that evidence and
quality failures do not reliably turn into agent actions.

## Goal

Turn the current bounded pipeline into a minimal but real research loop that can:

- inspect the current plan, evidence, warnings, and answer draft,
- decide whether coverage is good enough for a completed answer,
- produce traceable follow-up searches when evidence is weak, narrow, missing, or mismatched,
- avoid marking weak evidence as `completed`,
- return a useful partial or limited answer when bounded repair cannot produce enough evidence.

This iteration should make the system behave less like a fixed pipeline with trace metadata and more
like a small plan-act-observe-evaluate-repair loop.

## Architecture Direction

Add a small runtime decision layer rather than introducing a framework such as LangGraph or a
multi-agent stack.

The target loop remains bounded:

```text
plan
  -> search
  -> observe evidence and warnings
  -> decide next research action
  -> search more or generate answer
  -> evaluate draft
  -> repair/search more/downgrade/stop
```

The new decision layer should be explicit and testable:

- typed decision contract,
- deterministic fallback for offline tests,
- LLM-backed decision path for live behavior,
- trace metadata that records the decision, rationale, evidence gap, and selected action.

## Motivating Live Findings

These findings motivated this iteration:

- `What happened to Apple over the last month?`
  - Current behavior: improved answer shape after prompt v3.
  - Remaining gap: still thin coverage, no active broadening unless mechanical sufficiency trips.
- `What happened to Meta over the last month?`
  - Current behavior: `status=completed`, `providers=["finnhub"]`, `evidence_count=3`.
  - Semantic evaluator: `partial`, failure mode `weak_evidence_promoted`.
  - Required change: do not stop completed when coverage is semantically or structurally weak.
- `Recently, what happened to the baijiu sector?`
  - Current behavior: `status=limited`, no evidence, no provider coverage, no meaningful expansion.
  - Required change: before stopping, try bounded query expansion and representative-entity search.

Agent-2 remains better on the user-visible behavior because it issues several searches and tries
alternate formulations before giving up. This project has stronger contracts and traces, but those
contracts are not yet driving enough action.

## Target Behavior Changes

- Weak evidence must not be promoted to a completed answer.
- No-evidence industry questions must show multiple bounded retrieval attempts before returning
  limited.
- Company last-month questions must broaden retrieval when the evidence window is too narrow or the
  source set is too thin.
- Industry expansion must not depend on one hardcoded technology or renewable-energy facet list.
- The final trace must show why the agent searched more, what it tried, and why it stopped.
- The answer generator should receive an explicit answer mode: completed, partial, or limited.

## Non-Goals

- Do not add another news provider in this iteration.
- Do not implement claim-level semantic support verification.
- Do not replace the whole orchestrator with LangGraph or a multi-agent framework.
- Do not rewrite the answer prompt again unless a stage exposes a small contract mismatch.
- Do not hardcode a baijiu-only solution as the product behavior.
- Do not treat harness reports as the product answer.

## Definition Of Done

This iteration is done when:

- Runtime decisions can choose `search_more`, `generate_answer`, `return_limited`, or
  `stop_completed` based on evidence coverage and answer quality.
- Search-more can execute more than one bounded query candidate and records each attempt.
- Industry/no-ticker questions can expand through model-proposed or contract-provided
  representative entities and terms without a one-off hardcoded facet list.
- A Meta-like weak evidence case cannot finish as `completed` unless coverage improves.
- A baijiu-like industry case attempts meaningful expansion before returning limited.
- Apple-like company questions keep the improved answer shape while gaining better coverage
  behavior.
- Unit, integration, ruff, and live smoke verification are recorded in stage tracks.

## Risks

- LLM decision output can be unstable. Mitigation: strict JSON schema, validation, deterministic
  fallback, trace every decision.
- Query expansion can become noisy. Mitigation: cap attempts, dedupe queries, filter evidence, and
  stop with explicit limitations.
- Representative-entity expansion can overfit. Mitigation: the planner or decision model proposes
  entities per question; code executes the contract rather than carrying a large sector taxonomy.
- Costs and latency can grow. Mitigation: one decision call per evaluation point, bounded repair
  budget, and existing latency warnings.
