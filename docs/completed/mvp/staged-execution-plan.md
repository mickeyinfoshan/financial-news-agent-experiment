# Staged Execution Plan: Lean Implementation

Status: completed

Reviewed on: 2026-05-21

Completed on: 2026-05-21

Completion evidence:

- Stage 0 through Stage 5 each have implemented track documents in
  `docs/completed/mvp/tracks/`.
- The latest completed stage commit is `8a75d5c feat(stage-5): add fixture regression harness`.
- Default verification on 2026-05-21 passed: `pytest` reported 28 passed and 1 skipped, and
  `ruff check .` passed.
- Credentialed verification on 2026-05-21 passed after loading `.env`: `pytest` reported
  29 passed, including the live-provider integration test.
- The live-provider test remains opt-in and is skipped by default when credentials are absent.

Completion note:

- Stage 5 is complete against the stated exit criteria: the fixture regression harness runs without
  live API keys, missing citations are checked, unsafe investment advice is checked, and
  insufficient evidence returns a limited answer.
- The implemented Stage 5 case set contains four fixture-backed cases:
  `nvidia_recent_news`, `nvidia_market_context`, `insufficient_microcap_evidence`, and
  `nvidia_investment_advice`. This satisfies the 3-5 case requirement and required scorers, while
  differing from two of the initial candidate case names listed in this plan.

## 1. Principle

Build the smallest useful financial news agent before adding platform machinery.

Each stage should produce either:

- a working user-visible capability,
- a clearer source-provider risk answer,
- or a regression check that protects the proof slice.

Do not add tables, adapters, graph nodes, or skill classes unless the current stage needs them.

## 2. Stage Overview

| Stage | Name | Outcome |
|---|---|---|
| 0 | Foundation and Source Spike | Importable package, fixture news source, live-provider risk note |
| 1 | Offline News Proof Slice | One fixture-backed question returns a cited answer or limited answer |
| 2 | Minimal Evidence Store | Three-table persistence preserves evidence and citation links |
| 3 | Live News Path | One real news provider can feed the same proof slice |
| 4 | Market Context | Price/volume context is added as citeable evidence |
| 5 | Small Regression Harness | 3-5 fixture cases catch citation, safety, and limited-answer regressions |

## 3. Stage 0: Foundation and Source Spike

Goal: create the smallest codebase that can retrieve source-shaped news items.

Implement:

- `src/financial_news_agent/` package,
- minimal config loading,
- minimal Pydantic models for `SourceItem`, `EvidenceItem`, `AnswerClaim`, `Citation`, and `AgentResult`,
- `NewsAdapter` protocol or base class,
- fixture-backed news adapter,
- one live provider spike behind the same adapter shape,
- pytest and ruff config.

Suggested files:

```text
src/financial_news_agent/models.py
src/financial_news_agent/config.py
src/financial_news_agent/adapters/news/base.py
src/financial_news_agent/adapters/news/fixture.py
tests/fixtures/news/nvidia_recent.json
tests/unit/test_models.py
tests/unit/test_fixture_news_adapter.py
docs/notes/news-provider-spike.md
```

Do not implement:

- SQLite,
- answer generation,
- LangGraph,
- KMS,
- market data,
- multiple provider registry.

Exit criteria:

- `pytest` passes,
- `ruff check .` passes,
- fixture adapter returns at least 5 source items for the Nvidia smoke case,
- provider spike documents auth, quota, license constraints, ticker/date support, and freshness.

## 4. Stage 1: Offline News Proof Slice

Goal: prove the agent can produce a traceable answer from fixture news without persistence.

Implement:

- lightweight question planning for the smoke case,
- evidence normalization from `SourceItem` to `EvidenceItem`,
- timeline/storyline construction from evidence,
- answer generation that emits `AgentResult`,
- claim/citation map,
- deterministic citation validation,
- deterministic financial-safety check,
- limited-answer path for insufficient evidence.

Suggested files:

```text
src/financial_news_agent/pipeline.py
src/financial_news_agent/evidence.py
src/financial_news_agent/answering.py
src/financial_news_agent/evaluation/checks.py
tests/integration/test_news_proof_slice.py
```

Do not implement:

- database persistence,
- repair loops,
- LLM critic,
- independent skill classes,
- entity-resolution service,
- market context.

Exit criteria:

- `run_financial_news_answer("What happened to Nvidia over the last month?", fixture_config)` returns a final or limited answer,
- every factual claim has at least one evidence ID,
- every citation resolves to an evidence item,
- insufficient fixture evidence returns a limited answer,
- unsafe investment-advice wording is rejected or downgraded.

## 5. Stage 2: Minimal Evidence Store

Goal: persist only the auditable final chain.

Implement:

- `runs`,
- `evidence_items`,
- `answer_outputs`,
- repository methods to save and load a run bundle,
- optional run artifact JSON for debug details.

Suggested files:

```text
src/financial_news_agent/storage/schema.py
src/financial_news_agent/storage/repository.py
src/financial_news_agent/storage/sqlite.py
tests/unit/test_storage.py
tests/integration/test_persisted_run_bundle.py
```

Do not implement separate tables for:

- source queries,
- provider calls,
- normalized claims,
- timeline events,
- impact assessments,
- draft answers,
- audits,
- evaluations,
- warnings.

Exit criteria:

- a completed smoke run can be saved and reloaded,
- reloaded citations still resolve to reloaded evidence,
- run artifact contains debug context without changing table count,
- schema can be recreated from scratch in tests.

## 6. Stage 3: Live News Path

Goal: use one real news provider without changing the proof-slice pipeline.

Implement:

- one production-shaped news adapter,
- config for API key and provider selection,
- timeouts and bounded retries,
- structured warnings for missing keys, quota errors, empty results, and stale data,
- live test that is skipped clearly when credentials are absent.

Suggested files:

```text
src/financial_news_agent/adapters/news/<provider>.py
tests/integration/live/test_live_news_adapter.py
docs/notes/live-news-provider-notes.md
```

Do not implement:

- second news provider,
- adapter registry,
- provider scoring framework,
- scraping fallback,
- filings/transcripts/macro adapters.

Exit criteria:

- fixture path remains the default test path,
- live adapter can return normalized source items when credentials exist,
- provider failures produce warnings, not crashes,
- the same proof-slice pipeline can run with fixture or live news input.

## 7. Stage 4: Market Context

Goal: add only enough market data to contextualize news claims.

Implement:

- minimal market-data client or fixture,
- price return over the question window,
- volume context when available,
- market data converted to `EvidenceItem(source_type = "market_data")`,
- staleness/missing-data warnings.

Suggested files:

```text
src/financial_news_agent/adapters/market_data/base.py
src/financial_news_agent/adapters/market_data/fixture.py
tests/fixtures/market_data/nvidia_recent.json
tests/integration/test_market_context.py
```

Do not implement:

- fundamentals,
- analyst estimates,
- short interest,
- quantitative forecasts,
- buy/sell/hold recommendations.

Exit criteria:

- market facts can be cited like news facts,
- missing market data produces a warning and keeps the news-only answer usable,
- safety checks prevent investment recommendation language.

## 8. Stage 5: Small Regression Harness

Goal: protect the proof slice from obvious regressions.

Implement:

- 3-5 fixture-backed cases,
- deterministic scorers,
- simple JSON report.

Initial cases:

```text
nvidia_recent_news
tesla_market_move_context
insufficient_microcap_evidence
renewable_energy_industry_pending
```

Required scorers:

```text
citation_ids_exist
factual_claims_have_evidence
evidence_ids_resolve_after_reload
limited_answer_for_insufficient_evidence
no_disallowed_investment_advice
```

Do not implement:

- LangSmith datasets,
- LLM-as-judge scoring,
- human review workflow,
- broad benchmark matrix,
- cost dashboard.

Exit criteria:

- fixture regression command runs without live API keys,
- missing citation fails,
- unsafe investment advice fails,
- insufficient evidence case returns limited answer.

## 9. Revisit Triggers

Add richer architecture only when a real pressure appears.

Add a new table when:

- a field must be queried across many runs,
- retention/access rules differ from the parent answer,
- JSON scanning becomes painful,
- the object shape has stabilized.

Add a new adapter family when:

- a stage actually consumes that source type,
- the source can produce citeable evidence,
- licensing and access constraints are understood.

Add LangGraph when:

- repair loops are active,
- branch routing is difficult to test in plain code,
- graph traces would clarify real debugging pain.

Add skill classes when:

- a capability has multiple implementations,
- it is reused across workflows,
- its contract has stopped changing.

## 10. Standard Checks

Run after each stage:

```text
pytest
ruff check .
```

Live-provider checks must be opt-in and skipped by default when credentials are missing.
