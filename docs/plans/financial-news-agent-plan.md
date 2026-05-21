# Financial News Agent: Lean Plan

Status: draft

Reviewed on: 2026-05-21

## 1. Goal

Build a small financial news agent that can answer a recent public-company or industry question with:

- source-backed evidence,
- a concise storyline,
- cautious future-impact analysis,
- citations from answer claims to evidence,
- a lightweight self-check before returning the answer.

The first version should prove the value loop, not pre-build a research platform.

## 2. MVP Proof Slice

The MVP target is one end-to-end path:

```text
Question:
What happened to Nvidia over the last month?

Expected behavior:
- retrieve recent news from one configured news source or fixture pack
- normalize source items into evidence records
- generate a short timeline and answer
- attach citations from factual claims to evidence IDs
- run deterministic citation and safety checks
- return either a cited answer or a limited answer with explicit gaps
```

Market data may be added after the news-only path works. KMS is out of scope until a real KMS API and permission model are known.

## 3. Lean Architecture

Start with a plain importable pipeline:

```text
user question
  -> lightweight planning
  -> news retrieval
  -> evidence normalization
  -> answer generation
  -> citation and safety check
  -> final or limited answer
```

Initial modules:

```text
models/
adapters/news/
storage/
answering/
evaluation/
```

Do not introduce LangGraph, multi-agent routing, provider registries, or full skill boundaries until the single path works and the need is visible.

## 4. Traceability Contract

Traceability means the final answer can be audited:

```text
AnswerClaim -> Citation -> EvidenceItem -> Source metadata
```

It does not mean every intermediate object needs its own database table.

For MVP, persist only:

- run metadata,
- evidence items,
- final answer,
- claim/citation map,
- evaluation and warnings.

Intermediate planning, timeline construction, audit details, and prompt traces can live inside a run artifact JSON until there is a concrete query/reporting need.

## 5. Adapters

Use adapter abstractions only where volatility is real.

MVP adapters:

- `NewsAdapter`: required.
- `MarketDataClient`: optional after the news path works.
- `NullKMSAdapter`: returns an explicit disabled warning.

Defer:

- KMS permissions and redaction behavior,
- filings/transcripts/macro/analyst adapters,
- adapter registry/factory abstractions,
- multiple provider aggregation.

## 6. Self-Check

The first quality gate should be deterministic:

- every factual claim has at least one evidence ID,
- every citation points to an existing evidence item,
- forward-looking language is marked as scenario/uncertainty, not certainty,
- investment advice language is blocked or rewritten,
- source gaps produce a limited answer rather than unsupported analysis.

An LLM critic can be added later, after the deterministic checks are useful.

## 7. Deferred Reference Designs

Detailed skill and LangGraph designs were moved to:

```text
docs/archive/deferred-plans/
```

Those files are reference material, not current implementation scope.

## 8. Success Criteria

The lean MVP is successful when:

- one fixture-backed run completes without network access,
- one live-source spike can retrieve usable news,
- final factual claims cite persisted evidence,
- missing evidence produces a limited answer,
- tests cover the proof slice without requiring live API keys.
