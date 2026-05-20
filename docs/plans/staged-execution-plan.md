# Staged Execution Plan

Status: draft

Related docs:

- [Financial News Agent: Rough Plan](financial-news-agent-plan.md)
- [MVP Implementation Roadmap](mvp-implementation-roadmap.md)
- [LangGraph Workflow Design](langgraph-workflow-design.md)
- [Data Contracts and Evidence Store Design](data-contracts-and-evidence-store.md)
- [Evaluation Harness Design](evaluation-harness-design.md)

Reviewed on: 2026-05-20

## 1. Purpose

This plan defines the execution phases for the financial news agent MVP.

Each phase has:

- A clear scope boundary.
- A concrete goal.
- Explicit out-of-scope items.
- Expected deliverables.
- Verification methods.
- A required phase summary under `docs/summary/`.
- An exit gate before moving to the next phase.

The execution rule is simple: do not connect live providers or build user-facing interfaces until the core workflow is deterministic, traceable, and fixture-tested.

Every phase must end with a short summary document in `docs/summary/`. The summary is part of the phase exit gate, not optional status prose.

## 2. Phase Overview

| Phase | Name | Scope Goal | Main Verification |
|---|---|---|---|
| 0 | Foundation | Create importable package and test skeleton | Package import, pytest, ruff, graph smoke placeholder |
| 1 | Contracts and Store | Implement traceable data contracts and persistence | Model validation and SQLite repository tests |
| 2 | Mock Sources | Add deterministic source adapters and fixtures | Mock retrieval and fixture tests |
| 3 | Skill Layer | Implement typed skill interfaces and deterministic MVP behavior | Skill unit tests and contract tests |
| 4 | Graph Workflow | Wire LangGraph state, nodes, storage, and repair routing | End-to-end mock graph tests |
| 5 | Answer Quality | Add answer generation, evidence audit, critic, and limited-answer path | Claim/citation/audit/evaluation tests |
| 6 | Evaluation Harness | Add benchmark cases, scorers, and reports | Fixture-backed benchmark run |
| 7 | Live Providers | Add first real news and market data providers | Live-source integration checks plus fixture regression |

## 3. Phase Summary Requirement

After completing development and verification for each phase, create a summary document:

```text
docs/summary/phase-<n>-<short-name>-summary.md
```

Examples:

```text
docs/summary/phase-0-foundation-summary.md
docs/summary/phase-1-contracts-and-store-summary.md
docs/summary/phase-4-graph-workflow-summary.md
```

Each summary must include:

```text
# Phase <n>: <Name> Summary

Date:
Commit or branch:

## Scope Completed
- What was implemented.

## Files Changed
- Important files or directories.

## Validation Run
- Commands run.
- Result of each command.

## Evidence
- Test counts, report paths, run IDs, or persisted artifact paths.

## Deviations
- Any planned scope not completed.
- Any added scope.

## Risks and Follow-Ups
- Known limitations.
- Items to carry into the next phase.

## Exit Gate Decision
- pass | blocked
- Reason.
```

Summary rules:

- Write the summary after validation, not before.
- Include exact validation commands and results.
- If a validation command cannot run, state why and mark the exit gate blocked unless the reason is explicitly accepted.
- Do not move to the next phase until the summary exists and says `Exit Gate Decision: pass`.
- Keep summaries factual; avoid rewriting the whole implementation plan.

## 4. Phase 0: Foundation

### Scope

Create the project structure required for core workflow development.

In scope:

- Importable `src/financial_news_agent/` package.
- Module folders for `models`, `skills`, `adapters`, `graph`, `storage`, and `eval`.
- Test folders for unit, integration, fixture, and benchmark tests.
- Python dependencies and dev tooling.
- Minimal package import test.

Out of scope:

- User-facing interface.
- Real provider adapters.
- LLM prompts.
- SQLite schema beyond placeholders.

### Goal

The repository should be ready for incremental, test-driven implementation without external services.

### Deliverables

```text
src/financial_news_agent/
tests/unit/
tests/integration/
tests/fixtures/
tests/benchmarks/
pyproject.toml dependency and tool config
```

### Verification

Run:

```text
pytest
ruff check .
```

Expected checks:

- Package imports cleanly.
- Empty or placeholder graph construction test passes.
- No external API keys are required.

### Exit Gate

Move to Phase 1 only when the package imports cleanly, the test runner is stable, and `docs/summary/phase-0-foundation-summary.md` records the completed validation with `Exit Gate Decision: pass`.

## 5. Phase 1: Contracts and Store

### Scope

Implement the data contracts and first-party persistence layer that make traceability possible.

In scope:

- Pydantic models for plans, entities, source queries, evidence, claims, citations, events, evaluations, and warnings.
- ID and hash helpers.
- SQLite schema and repository.
- JSONL export from persisted records.
- Validation helpers for claim-to-evidence and citation-to-evidence links.

Out of scope:

- Retrieval logic.
- LLM calls.
- LangGraph node execution.
- Live source providers.

### Goal

Every future workflow step can read and write typed, validated, traceable records.

### Deliverables

```text
src/financial_news_agent/models/
src/financial_news_agent/storage/
tests/unit/models/
tests/unit/storage/
tests/integration/test_evidence_store.py
```

### Verification

Unit tests:

- Invalid score ranges fail validation.
- Invalid time windows fail validation.
- KMS evidence without access metadata fails validation.
- Citations referencing missing evidence fail validation.
- Hash helpers are deterministic.

Integration tests:

- Create a run.
- Persist source queries and evidence records.
- Persist answer claims and citations.
- Reload a full run bundle.
- Export JSONL and compare counts with SQLite records.

### Exit Gate

Move to Phase 2 only when evidence, claims, citations, warnings, and evaluations can round-trip through SQLite, and `docs/summary/phase-1-contracts-and-store-summary.md` records the completed validation with `Exit Gate Decision: pass`.

## 6. Phase 2: Mock Sources

### Scope

Implement deterministic adapters and fixture data for the MVP smoke scenario.

In scope:

- Mock news adapter.
- Mock market data adapter.
- Mock KMS adapter with enabled, disabled, denied, and redacted paths.
- Fixture pack for the Nvidia recent-news smoke case.
- Provider-call metadata and warning generation.

Out of scope:

- Real provider integration.
- Semantic search.
- Complex KMS permissions beyond policy fixtures.
- Answer generation.

### Goal

The system can retrieve realistic-enough source candidates without network access.

### Deliverables

```text
src/financial_news_agent/adapters/news/mock.py
src/financial_news_agent/adapters/market_data/mock.py
src/financial_news_agent/adapters/kms/mock.py
tests/fixtures/news/nvidia_recent.json
tests/fixtures/market_data/nvidia_recent.json
tests/fixtures/kms/
```

### Verification

Unit tests:

- Mock news returns ranked candidates.
- Duplicate news candidates can be identified by URL or hash.
- Mock market data returns bounded time series.
- Disabled KMS returns explicit warning.
- Redacted KMS fixture never exposes unredacted text.

Integration tests:

- A deterministic retrieval bundle can be loaded from fixtures.
- Provider warnings are persisted with the run.

### Exit Gate

Move to Phase 3 only when source candidates can be produced deterministically from fixtures and normalized enough for skill inputs, and `docs/summary/phase-2-mock-sources-summary.md` records the completed validation with `Exit Gate Decision: pass`.

## 7. Phase 3: Skill Layer

### Scope

Implement typed skill interfaces and minimal deterministic MVP behavior.

In scope:

- `QueryPlanningSkill`.
- `EntityResolutionSkill`.
- `NewsSearchSkill`.
- `MarketDataSkill`.
- `KMSRetrievalSkill`.
- `EvidenceSynthesisSkill`.
- `ImpactAnalysisSkill`.
- Typed request and response models for each skill.
- Deterministic implementations or mock LLM client behavior where needed.

Out of scope:

- Full prompt optimization.
- Live LLM model evaluation.
- LangGraph routing.
- Final answer quality scoring.

### Goal

Each skill can be tested independently and can produce graph-ready outputs from typed inputs.

### Deliverables

```text
src/financial_news_agent/skills/
tests/unit/skills/
tests/fixtures/skills/
```

### Verification

Contract tests:

- Every skill accepts only typed requests.
- Every skill returns validated typed responses.
- Every response includes trace metadata.

Behavior tests:

- Query planning produces a company-recent-news plan for the smoke question.
- Entity resolution resolves Nvidia / NVDA.
- News search preserves provider metadata and ranks relevant sources.
- Market data retrieval returns price and volume context.
- KMS disabled path is explicit and non-fatal.
- Evidence synthesis creates dated timeline events with evidence IDs.
- Impact analysis attaches evidence IDs and caveats.

### Exit Gate

Move to Phase 4 only when the smoke scenario can run skill-by-skill without graph orchestration, and `docs/summary/phase-3-skill-layer-summary.md` records the completed validation with `Exit Gate Decision: pass`.

## 8. Phase 4: Graph Workflow

### Scope

Wire the skills, adapters, state model, and storage repository into the LangGraph workflow.

In scope:

- `FinancialNewsAgentState`.
- Graph node functions.
- Retrieval fan-out.
- Evidence normalization node.
- Persistence after required nodes.
- Pass / repair / fail routing.
- One repair loop.
- Internal graph runner callable for tests.

Out of scope:

- User-facing interface.
- Live providers.
- Advanced multi-agent branches.
- Vector search.

### Goal

The full mock workflow can answer the smoke question end-to-end with persisted evidence and traceable intermediate records.

### Deliverables

```text
src/financial_news_agent/graph/state.py
src/financial_news_agent/graph/workflow.py
src/financial_news_agent/graph/nodes/
tests/unit/graph/
tests/integration/test_mock_workflow.py
```

### Verification

Unit tests:

- Nodes map graph state into skill requests correctly.
- Node outputs are validated before state updates.
- Conditional routing respects pass, repair, fail, and repair budget.
- KMS disabled path continues with warning.

End-to-end tests:

- Smoke question completes through the graph.
- Evidence is persisted before synthesis and answer generation.
- Forced citation failure triggers exactly one repair loop.
- Repair exhaustion returns a limited answer.
- Run bundle can be reloaded from storage after completion.

### Exit Gate

Move to Phase 5 only when the graph can complete a deterministic smoke run, preserve all required traceability records, and `docs/summary/phase-4-graph-workflow-summary.md` records the completed validation with `Exit Gate Decision: pass`.

## 9. Phase 5: Answer Quality

### Scope

Implement answer generation, evidence auditing, answer criticism, and limited-answer behavior.

In scope:

- Draft answer model.
- Structured answer claim extraction or generation.
- Citation mapping.
- `EvidenceAuditSkill`.
- `AnswerCriticSkill`.
- Deterministic safety checks.
- Limited-answer path for insufficient evidence or failed evaluation.

Out of scope:

- Polished user-facing formatting beyond structured sections.
- Personalized financial advice.
- Quantitative forecasts.
- Human review workflow.

### Goal

The system should not return an answer unless important claims are cited, auditable, and pass the quality threshold.

### Deliverables

```text
src/financial_news_agent/skills/evidence_audit.py
src/financial_news_agent/skills/answer_critic.py
src/financial_news_agent/graph/nodes/answer_generation.py
src/financial_news_agent/graph/nodes/evidence_audit.py
src/financial_news_agent/graph/nodes/answer_evaluation.py
tests/unit/skills/test_evidence_audit.py
tests/unit/skills/test_answer_critic.py
tests/integration/test_answer_quality_flow.py
```

### Verification

Unit tests:

- Every factual claim requires evidence IDs.
- Missing citation IDs fail validation.
- Unsupported claims produce audit findings.
- Forecasts presented as facts are relabeled or rejected.
- Investment-advice language fails deterministic safety checks.

Integration tests:

- Passing answer returns `overall = pass`.
- Unsupported claim returns `overall = repair`.
- Safety violation returns `overall = fail`.
- Limited answer includes explicit limitations and does not overclaim.

### Exit Gate

Move to Phase 6 only when the answer path can pass, repair, and fail safely under deterministic tests, and `docs/summary/phase-5-answer-quality-summary.md` records the completed validation with `Exit Gate Decision: pass`.

## 10. Phase 6: Evaluation Harness

### Scope

Build repeatable benchmark execution around the core workflow.

In scope:

- Benchmark YAML schema.
- Initial smoke and regression cases.
- Deterministic scorers.
- JSON and Markdown reports.
- Baseline comparison helpers.
- Fixture-backed benchmark execution.

Out of scope:

- Large live-source benchmark set.
- Human review tooling.
- Production monitoring.

### Goal

Changes to models, prompts, skills, adapters, or graph routing should be measurable against a stable fixture-backed benchmark.

### Deliverables

```text
src/financial_news_agent/eval/cases.py
src/financial_news_agent/eval/scorers.py
src/financial_news_agent/eval/report.py
tests/benchmarks/cases/smoke.yaml
tests/benchmarks/cases/regression.yaml
tests/integration/test_evaluation_harness.py
```

### Verification

Benchmark checks:

- Smoke dataset runs without live API keys.
- Report includes scores, failures, repair rate, limited-answer rate, and latency.
- Citation IDs in benchmark outputs all resolve to persisted evidence.
- Safety failure fails the critical benchmark case.
- Regression comparison highlights score drops against baseline.

### Exit Gate

Move to Phase 7 only when fixture-backed benchmarks can catch citation, safety, retrieval, and timeline regressions, and `docs/summary/phase-6-evaluation-harness-summary.md` records the completed validation with `Exit Gate Decision: pass`.

## 11. Phase 7: Live Providers

### Scope

Add the first real provider adapters after the deterministic workflow is proven.

In scope:

- One real financial news provider adapter.
- One real market data provider adapter.
- Provider configuration and secrets loading.
- Retry, timeout, rate-limit, and partial-failure behavior.
- Live-source integration tests that are separate from default fixture tests.

Out of scope:

- KMS production integration unless the API and permissions are defined.
- Multiple provider aggregation.
- User-facing interface.
- Production deployment.

### Goal

The same core graph should run against live sources without weakening traceability or fixture-backed regression coverage.

### Deliverables

```text
src/financial_news_agent/adapters/news/<provider>.py
src/financial_news_agent/adapters/market_data/<provider>.py
src/financial_news_agent/config.py
tests/integration/live/
```

### Verification

Live checks:

- Provider adapters return normalized candidates with provider metadata.
- Provider failures produce structured warnings.
- Live run persists evidence, citations, audit output, and evaluation output.
- Fixture-backed benchmark still passes after live adapters are added.

Operational checks:

- Timeouts are enforced.
- Retries are bounded.
- Missing API keys skip live tests clearly.
- License metadata is recorded for each live source.

### Exit Gate

The MVP is ready for interface planning only when live providers can run through the same core workflow, the fixture benchmark remains green, and `docs/summary/phase-7-live-providers-summary.md` records the completed validation with `Exit Gate Decision: pass`.

## 12. Cross-Phase Gates

These checks apply after every phase:

```text
pytest
ruff check .
```

Additional invariant checks:

- No stage may require live API keys before Phase 7.
- No user-facing interface work before the core workflow and harness pass.
- Every completed phase must have a matching `docs/summary/phase-*-summary.md` document.
- Every persisted answer claim must map to existing evidence IDs.
- Every source-derived record must preserve provider and hash metadata.
- Every repair path must be bounded.
- Every safety failure must prevent normal answer return.

## 13. Execution Order

Execute strictly in this order:

```text
Phase 0 -> Phase 1 -> Phase 2 -> Phase 3 -> Phase 4 -> Phase 5 -> Phase 6 -> Phase 7
```

Parallel work is acceptable only when write scopes are clearly separate:

- Models and storage can be developed in parallel only after shared model names are agreed.
- Mock adapters can be developed independently by source type.
- Evaluation scorers can begin after the first persisted run bundle exists.
- Live adapters should not start before fixture-backed graph and harness are stable.
