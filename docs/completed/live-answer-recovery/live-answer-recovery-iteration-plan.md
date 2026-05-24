# Live Answer Recovery Iteration Plan

Status: completed

Branch: `codex/live-answer-recovery`

Created on: 2026-05-24

Related task: `docs/tasks/goal.md`

## Goal

Make the default live agent path produce a useful answer when real evidence exists.

The provider expansion iteration proved that Marketaux can be called and that `multi` routing can
combine provider capabilities. It did not fix the user-facing failure: the default live path can
retrieve evidence and still return a generic limited answer that says "fixture evidence", drops the
available findings, or fails a citation marker check.

This iteration is not about adding another source. It is about making the current live path recover:

```text
live evidence exists
  -> do not hard-limit with a blank refusal
  -> answer from cited evidence, or return cited partial findings with explicit gaps
  -> repair provider/query gaps once when that can realistically improve retrieval
```

## Observed Failure

The current default smoke for:

```text
What happened to Meta over the last month?
```

with `AgentConfig(news_provider="multi", answer_generator="llm")` returned:

- `status: limited`,
- `route: partial_findings`,
- `providers: ['finnhub']`,
- 10 Finnhub evidence items,
- Marketaux attempted but returned empty results,
- `evidence_window_too_narrow`,
- `quality_check_failed` for unsupported citation marker `...`,
- final text: generic limited answer mentioning "fixture evidence".

This is a live-answer recovery failure, not a provider count failure.

## Architecture Direction

Keep the existing lightweight agent loop and existing provider boundary.

The target behavior is:

```text
plan
  -> search providers
  -> observe provider/evidence gaps
  -> repair retrieval once if a provider-usable query can change the result
  -> decide complete vs useful-partial vs hard-limited
  -> generate cited answer or cited partial findings
  -> run quality gate
  -> if quality fails, fall back to cited partial findings from current evidence
```

The important design split is:

- no evidence: short hard-limited answer with the concrete retrieval/provider failure,
- some evidence: cited partial findings, never a blank generic refusal,
- enough diverse evidence: completed answer with storyline and cautious future-impact analysis.

## Non-Goals

- Do not add another news provider.
- Do not implement claim-level semantic verification.
- Do not introduce LangGraph or a multi-agent framework.
- Do not add hardcoded company or industry facet lists.
- Do not build a broad benchmark platform.
- Do not hide provider gaps behind confident language.
- Do not treat passing offline fixture tests as proof that live behavior is fixed.

## Definition Of Done

- Live limited answers never mention "fixture evidence" unless the configured provider is actually
  fixture.
- If live news evidence exists, the final answer includes cited findings from that evidence or a
  completed cited answer.
- Quality-gate failure with evidence falls back to cited partial findings, not a blank limited
  answer.
- Search-more uses a provider-usable alternate query when Marketaux returns empty results or when
  the evidence gap can plausibly be improved by query text.
- Evidence sufficiency separates "not enough for completed answer" from "enough for useful partial
  answer".
- Citation markers in partial and fallback answers always resolve to real evidence IDs.
- Live smoke checks run with real providers and the configured LLM when credentials are available.
- Meta, Apple, and an industry question can be inspected from one live smoke report.

## Acceptance Smoke Questions

Use these as live behavior checks during the iteration:

```text
What happened to Meta over the last month?
What happened to Apple over the last month?
最近一个月白酒板块发生了什么？
```

Expected behavior:

- Meta and Apple must not return a generic hard-limited answer when Finnhub or Marketaux evidence
  exists.
- Marketaux empty results must not erase Finnhub evidence.
- The industry case must not depend on a hardcoded technology-company facet list.
- If the industry case has no usable evidence, the answer must state the concrete provider/query
  gap instead of pretending to answer.
- No live answer may contain unresolved citation markers or "fixture evidence" wording in a live
  provider run.

## Success Standard

This iteration succeeds only if the default live answer is more useful to read.

Green tests, more trace fields, or another provider warning are not enough. The output must contain
evidence-backed information when evidence exists, and it must make the missing coverage explicit
when evidence is absent.

## Risks

- A partial answer can still become generic analysis if it is not restricted to cited evidence.
- Query repair can become fake work if it only appends generic words like "reports sources".
- Relaxing sufficiency too much can promote thin evidence to a completed answer.
- Live provider behavior can be unstable; acceptance checks must record providers, warnings,
  evidence count, citations, and final route.
