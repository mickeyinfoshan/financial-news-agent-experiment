# MVP Implementation Roadmap: Lean Version

Status: completed

Reviewed on: 2026-05-21

Completed on: 2026-05-21

Completion evidence:

- Milestone 0 through Milestone 5 map to the implemented Stage 0 through Stage 5 track documents in
  `docs/completed/mvp/tracks/`.
- The latest completed milestone commit is `8a75d5c feat(stage-5): add fixture regression harness`.
- Default verification on 2026-05-21 passed: `pytest` reported 28 passed and 1 skipped, and
  `ruff check .` passed.
- Credentialed verification on 2026-05-21 passed after loading `.env`: `pytest` reported
  29 passed, including the live-provider integration test.
- The live-provider test remains opt-in and is skipped by default when credentials are absent.

Completion note:

- The lean MVP roadmap is complete through Milestone 5: package skeleton, fixture news adapter,
  cited proof slice, minimal persistence, live news path, market context, and the small evaluation
  harness are implemented.

## 1. Purpose

This roadmap removes platform-level work from the first implementation pass. The first milestone should prove that the agent can answer one financial news question with auditable citations.

## 2. Milestone 0: Skeleton and Provider Spike

Goal: prove the project can import, test, and retrieve at least one usable source item.

Tasks:

- create `src/financial_news_agent/`,
- add minimal Pydantic models,
- add pytest and ruff config,
- implement one fixture-backed news adapter,
- spike one candidate live news provider behind the same interface.

Acceptance:

- package imports cleanly,
- fixture adapter returns source items,
- live provider spike documents coverage, auth, quota, and licensing constraints,
- no live API key is required for default tests.

## 3. Milestone 1: News-Only Proof Slice

Goal: answer the Nvidia smoke question with fixture-backed news evidence.

Tasks:

- normalize news source items into `EvidenceItem`,
- generate a short timeline and answer,
- produce `AnswerClaim` and `Citation` objects,
- run deterministic citation and safety checks.

Acceptance:

- every factual claim cites an existing evidence item,
- unsupported claims produce a limited answer,
- one fixture-backed test runs end to end.

## 4. Milestone 2: Minimal Persistence

Goal: persist only the auditable answer chain.

Tasks:

- implement `runs`, `evidence_items`, and `answer_outputs`,
- add repository methods for saving and loading a run bundle,
- write optional run artifact JSON for debugging.

Acceptance:

- a completed smoke run can be reloaded,
- citation IDs still resolve after reload,
- run artifact contains debug context without expanding the table count.

## 5. Milestone 3: Live News Path

Goal: feed the same proof slice from one real news provider.

Tasks:

- implement one production-shaped news adapter,
- add provider config and credential handling,
- add timeout, retry, and structured warning behavior,
- keep fixture-backed tests as the default path.

Acceptance:

- live adapter returns normalized source items when credentials exist,
- missing credentials skip live tests clearly,
- provider failures produce warnings,
- the proof-slice pipeline can run from fixture or live news input.

## 6. Milestone 4: Market Context

Goal: add only the market data needed to contextualize the answer.

Tasks:

- implement a minimal market data client or fixture,
- support price return and volume context,
- store market data as `EvidenceItem(source_type = market_data)`,
- caveat stale or missing market data.

Acceptance:

- market context can be cited like other evidence,
- missing market data does not block a news-only answer,
- no fundamentals, analyst estimates, or forecasting is required.

## 7. Milestone 5: Small Evaluation Set

Goal: prevent obvious regressions without building a full benchmark platform.

Tasks:

- add 3-5 fixture-backed cases,
- add deterministic scorers for citation existence, limited-answer behavior, and safety,
- generate a simple JSON or Markdown report.

Acceptance:

- smoke evaluation runs without live API keys,
- safety failure fails the test,
- missing citations fail the test.

## 8. Deferred Work

Defer until the proof slice is useful:

- LangGraph orchestration,
- LangSmith experiments,
- full skill layer,
- KMS integration,
- KMS permission/redaction simulation,
- filings/transcripts/macro/analyst adapters,
- provider registry,
- vector search,
- multi-agent research,
- large benchmark harness,
- user-facing UI.

## 9. Current Build Order

```text
models
fixture news adapter
answer proof slice
citation checks
minimal persistence
live news path
market context
small evaluation set
```
