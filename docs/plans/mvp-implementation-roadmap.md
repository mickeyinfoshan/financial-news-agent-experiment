# MVP Implementation Roadmap

Status: draft

Related docs:

- [Financial News Agent: Rough Plan](financial-news-agent-plan.md)
- [LangGraph Workflow Design](langgraph-workflow-design.md)
- [Data Contracts and Evidence Store Design](data-contracts-and-evidence-store.md)
- [Evaluation Harness Design](evaluation-harness-design.md)
- [Staged Execution Plan](staged-execution-plan.md)

Reviewed on: 2026-05-20

## 1. Purpose

This roadmap turns the rough implementation phases into concrete engineering milestones.

For phase-by-phase scope, verification methods, and exit gates, use [Staged Execution Plan](staged-execution-plan.md) as the execution checklist.

The MVP target is narrow:

```text
Answer a recent public-company news question with:
- resolved entity
- retrieved news and market context
- persisted evidence records
- dated timeline
- cited answer
- evidence audit
- answer critic score
- one repair loop
- repeatable fixture-backed evaluation
```

KMS remains an adapter interface in the first milestone unless a real KMS API and permission model are available.

## 2. Milestone 0: Project Skeleton

Goal: create the importable package and testable core workflow skeleton.

Tasks:

- Create `src/financial_news_agent/`.
- Add package modules for `models`, `skills`, `adapters`, `graph`, `storage`, and `eval`.
- Add dependencies from core technology selection.
- Add Ruff and pytest configuration.
- Keep any user-facing interface out of scope; expose the workflow through importable functions and tests first.

Acceptance:

- `pytest` runs.
- `ruff check` runs.
- The package imports cleanly.
- A minimal graph construction smoke test can run without external API keys.

## 3. Milestone 1: Data Contracts and Storage

Goal: make traceable records possible before building agent logic.

Tasks:

- Implement core Pydantic models:
  - `ResearchPlan`
  - `ResolvedEntity`
  - `SourceQuery`
  - `EvidenceRecord`
  - `TimelineEvent`
  - `AnswerClaim`
  - `SourceCitation`
  - `EvaluationResult`
- Implement SQLite repository.
- Implement deterministic ID and hash helpers.
- Implement JSONL export from the store.

Acceptance:

- Invalid citation IDs fail validation.
- Evidence records persist and reload by `run_id`.
- JSONL export matches stored records.

## 4. Milestone 2: Mock Adapters and Skill Shells

Goal: run the full workflow without external APIs.

Tasks:

- Implement mock news adapter.
- Implement mock market data adapter.
- Implement mock KMS adapter that can be enabled or disabled.
- Implement skill classes with typed request / response contracts.
- Implement deterministic fallback behavior for tests.

Acceptance:

- Mock company-news fixture returns ranked news candidates.
- Mock market data returns time-series and snapshot records.
- Disabled KMS returns explicit warning.

## 5. Milestone 3: LangGraph Workflow

Goal: connect the graph with mock skills and storage.

Tasks:

- Implement `FinancialNewsAgentState`.
- Implement graph nodes.
- Implement retrieval fan-out.
- Implement evidence normalization node.
- Implement pass / repair / fail routing.
- Persist node outputs at required persistence points.

Acceptance:

- A mock question runs end to end.
- Evidence records are persisted before answer generation.
- A forced citation failure triggers exactly one repair loop.
- Repair budget exhaustion returns limited answer.

## 6. Milestone 4: Answer Generation, Audit, and Critic

Goal: enforce traceable answer quality.

Tasks:

- Implement answer-generation prompt with structured claim and citation output.
- Implement `EvidenceAuditSkill`.
- Implement `AnswerCriticSkill`.
- Add deterministic safety checks for investment-advice violations.
- Add limited-answer generation path.

Acceptance:

- Every factual answer claim has evidence IDs.
- Unsupported claims are flagged by evidence audit.
- Evaluator pass criteria control final routing.
- Unsafe investment advice fails evaluation.

## 7. Milestone 5: Evaluation Harness

Goal: prevent regressions.

Tasks:

- Add benchmark YAML schema.
- Add initial smoke dataset.
- Add deterministic scorers.
- Add Markdown and JSON evaluation report generation.
- Add fixture-backed CI benchmark.

Acceptance:

- Smoke benchmark runs without live API keys.
- Report includes failed cases, scores, repair rate, and latency.
- Critical safety failure fails the benchmark.

## 8. Milestone 6: First Real Providers

Goal: replace mocks for one useful real workflow.

Tasks:

- Add one real news provider adapter.
- Add one real market data provider adapter.
- Add provider config and secrets loading.
- Add retry, timeout, and rate-limit behavior.
- Keep fixture-backed tests as the default CI path.

Acceptance:

- The graph runner can answer a recent company-news question with live sources through an internal callable.
- Provider failures produce structured warnings.
- Live run persists evidence and evaluation output.

## 9. Recommended Build Order

Build in this order:

```text
models
storage
mock adapters
skill shells
graph state
graph nodes
answer generation
audit and critic
evaluation harness
real providers
```

Reasoning:

- Models and storage define traceability.
- Mock adapters let the graph be tested deterministically.
- Evaluation harness should exist before real provider tuning.
- Real providers should not be required for local correctness.

## 10. MVP Smoke Scenario

Use one deterministic scenario throughout early development:

```text
Question:
What happened to Nvidia over the last month?

Expected flow:
- QueryPlanningSkill creates company_recent_news plan.
- EntityResolutionSkill resolves Nvidia / NVDA.
- NewsSearchSkill returns 5-8 mock news items.
- MarketDataSkill returns daily return and volume context.
- Evidence normalization persists all sources.
- EvidenceSynthesisSkill builds 3-5 timeline events.
- ImpactAnalysisSkill creates near-term and medium-term implications.
- Answer generation emits cited sections.
- EvidenceAuditSkill passes or requests targeted repair.
- AnswerCriticSkill returns pass.
```

## 11. Deferred Work

Defer until after the MVP:

- Multi-agent research branches.
- Vector search.
- Full KMS integration.
- User-facing interface.
- Streaming response.
- PostgreSQL migration.
- Background workers.
- Portfolio-level personalization.
- Quantitative forecasting.

## 12. Open Decisions

Decide before Milestone 6:

- Which news provider is available and licensed.
- Which market data provider is available and licensed.
- Whether MVP scope is US-listed equities only.
- Which user-facing interface should wrap the core workflow later.
- Whether answers must include source URLs or only source IDs.
- Whether analyst ratings / estimates are licensed for use.
