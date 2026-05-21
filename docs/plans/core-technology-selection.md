# Core Technology Selection: Financial News Agent

Status: draft

Related docs:

- [Financial News Agent: Rough Plan](financial-news-agent-plan.md)
- [Architecture Decision: Skills vs Multi-Agent](architecture-decision-skills-vs-multiagent.md)

Reviewed on: 2026-05-19

## 1. Scope

This document focuses only on core technology choices for the financial news agent.

In scope:

- Agent orchestration.
- Structured data contracts.
- Source adapters.
- Evidence and trace storage.
- Observability.
- Retrieval strategy.
- LLM integration.
- Self-evaluation.
- Evaluation harness.

Out of scope for now:

- User-facing interface design.
- HTTP API / FastAPI service layer.
- Frontend UI.
- Deployment topology.
- Background workers.
- Streaming interfaces.

These can be decided later once the core agent workflow is stable.

## 2. Selection Principles

The stack should optimize for:

- Traceability: every claim should map back to evidence.
- Explicit contracts: intermediate outputs should be structured and validated.
- Provider replaceability: news, market data, KMS, and LLM providers should be swappable.
- Evaluation readiness: the system should be easy to test with fixed benchmark cases.
- Controlled complexity: use frameworks only where they expose state, provenance, and debugging context.

## 3. Core Stack Summary

| Area | MVP Choice | Later Path | Rationale |
|---|---|---|---|
| Runtime | Python 3.12 | Python 3.12+ | Existing repo target; strong ecosystem for data retrieval, LLMs, and evaluation. |
| Data contracts | Pydantic | Pydantic | Validates evidence, claims, plans, citations, and evaluator output. |
| Orchestration | LangGraph StateGraph | More graph nodes, checkpointing, and optional multi-agent branches | The workflow is naturally stateful, conditional, and trace-heavy. |
| Graph nodes | LangGraph node functions | More nodes and conditional edges | Nodes are execution steps that read and update graph state. |
| Skill modules | Typed reusable modules | Reused across nodes and graph variants | Skills contain domain capability and business logic; nodes call them. |
| Observability | LangSmith tracing | LangSmith monitoring and production feedback loops | Gives run, node, model-call, and evaluator visibility without making traces the source of truth. |
| Source access | Adapter interfaces | More provider adapters | Prevents core workflow from depending on one data vendor. |
| HTTP client | httpx | httpx | Useful for async API adapters. |
| Retry handling | tenacity | tenacity + shared rate limits | External financial APIs need retry and quota control. |
| Evidence storage | SQLite + optional JSONL export | PostgreSQL + object storage | First-party evidence storage remains the source of truth for citations and audit data. |
| Search | Provider search + metadata + full text | Optional vector search | Start with deterministic retrieval; add semantic search when corpus size requires it. |
| Vector storage | Defer | Qdrant or pgvector | Not core for the first milestone. |
| LLM access | Provider-neutral client | Multiple model configs | Keeps model choice configurable and benchmarkable. |
| Evaluation | LangSmith experiments + custom rubrics | Batch reports + sampled human review | LangSmith manages datasets and experiment comparison; financial rubrics stay custom. |

## 4. Orchestration

### Decision

Use LangGraph as the MVP orchestration framework.

Each graph node should be a LangGraph execution step that calls one or more typed skills. In other words:

```text
LangGraph = workflow state, edges, branching, checkpointing, trace structure
Graph nodes = state transition functions inside the LangGraph workflow
Typed skills = reusable capability modules called by nodes
Pydantic = contracts for graph state and node payloads
LangSmith = observability, debugging, datasets, and experiments
```

Initial workflow:

```text
query_planning_node
entity_resolution_node
retrieval fan-out:
  news_retrieval_node
  market_data_retrieval_node
  kms_retrieval_node
evidence_normalization_node
evidence_synthesis_node
impact_analysis_node
answer_generation_node
evidence_audit_node
answer_evaluation_node
finish_or_repair conditional edge
```

### Rationale

The system's main risk is not whether it can call many tools; it is whether the final answer is traceable and defensible. LangGraph gives the agent an explicit state machine for retrieval, synthesis, citation audit, evaluation, and repair. That structure is a better fit than a hand-rolled pipeline once observability and evaluation are first-class requirements.

Using LangGraph from the start also avoids building a partial in-house orchestration framework. The graph should still stay conservative: one orchestrator graph, typed node functions, and controlled conditional edges.

### Skill vs Node Boundary

Do not use `skill` and `node` interchangeably.

```text
Skill
- Reusable domain capability.
- Has a typed request / response contract.
- Can be tested without LangGraph.
- Does not own graph state transitions.
- Examples: NewsSearchSkill, MarketDataSkill, EvidenceAuditSkill.

Node
- LangGraph execution step.
- Reads graph state and writes graph state updates.
- Calls one or more skills, adapters, or LLM clients.
- Owns routing-relevant outputs for conditional edges.
- Examples: news_retrieval_node, evidence_synthesis_node, answer_evaluation_node.
```

Mapping rules:

- One node may call one skill, for simple steps.
- One node may call several skills, for composite orchestration steps.
- One skill may be reused by several nodes or graph variants.
- A skill should not import or depend on LangGraph state directly.
- A node should stay thin: translate graph state into skill calls, then write validated state updates.

### Graph State

The graph state should include:

```text
user_question
resolved_entities
research_plan
source_queries
evidence_records
timeline_events
draft_answer
answer_claims
citations
evaluation_result
repair_count
run_trace_ids
```

### Boundaries

LangGraph should not replace:

- Pydantic contracts.
- Source adapter interfaces.
- First-party evidence storage.
- Citation mapping.
- Financial self-evaluation rubrics.

It should own orchestration state and execution flow, not source-of-truth business data.

## 5. Structured Contracts

### Decision

Use Pydantic models for all important internal boundaries.

Core models:

```text
UserQuestion
ResolvedEntity
ResearchPlan
SourceQuery
EvidenceRecord
NormalizedClaim
TimelineEvent
AnswerClaim
SourceCitation
EvaluationResult
AgentRunTrace
```

### Rationale

The agent should not pass unvalidated dictionaries between stages. Structured contracts make it possible to:

- Validate LLM outputs.
- Persist traceable intermediate state.
- Test each skill independently.
- Compare benchmark runs over time.

## 6. Source Adapters

### Decision

All external data access should go through provider-neutral adapters.

Adapter types:

```text
NewsSourceAdapter
MarketDataAdapter
FilingSourceAdapter
KMSAdapter
TranscriptAdapter
```

Each adapter should return normalized records plus retrieval metadata:

```text
provider
query
retrieved_at
raw_source_id
url_or_uri
published_at
raw_payload_hash
license_metadata
```

### Recommended MVP Sources

Use this source order:

1. Mock adapter for deterministic local development.
2. One licensed or free ticker-news provider adapter.
3. SEC EDGAR adapter for US company filings and primary-source confirmation.
4. Market data adapter for price / volume context.

### Candidate Providers

| Source Type | Candidates | Notes |
|---|---|---|
| Financial news | Finnhub, Alpha Vantage, Massive / Polygon-style APIs, GDELT | Choose based on license, quota, ticker tagging, and historical coverage. |
| Filings / primary source | SEC EDGAR | Strong default for US public companies. |
| Market data | Licensed market data provider, Finnhub, Alpha Vantage | Avoid relying on LLM memory for price or fundamentals. |
| KMS | Internal document system | Keep behind `KMSAdapter` until the real system is known. |

### Rationale

Provider adapters keep the core agent stable even if the data source changes. This is especially important because financial data licensing and API availability can change.

## 7. Evidence, Traces, and Observability

### Decision

Use first-party storage for evidence and LangSmith for execution observability.

Store structured data in SQLite:

```text
runs
source_queries
evidence_records
normalized_claims
timeline_events
answer_claims
citations
evaluation_results
```

Record LangGraph / LangSmith traces for:

```text
agent_run_started
graph_node_started
graph_node_completed
source_query_issued
llm_call_completed
evidence_normalized
answer_generated
citation_audit_completed
evaluation_completed
repair_branch_taken
```

JSONL trace export can still exist as a local debugging and benchmark artifact, but it should not be the primary observability layer.

### Later Path

Move to PostgreSQL when:

- Multiple users or services need concurrent access.
- Evidence and run history become operational data.
- Retention, governance, or access control requirements increase.

Use object storage later if raw source snapshots need to be retained.

### Rationale

LangSmith gives better run inspection, node-level debugging, model-call traces, dataset runs, and experiment comparison than hand-written trace files. SQLite still matters because LangSmith is not the product's evidence store. Financial source records, citation mappings, source hashes, and retention-sensitive metadata should remain in a first-party database.

## 8. Retrieval Strategy

### Decision

Start with layered deterministic retrieval.

Order of retrieval:

1. Provider search for fresh news.
2. Metadata filtering by ticker, company, industry, source type, publisher, and date range.
3. Local full-text search for previously stored evidence.
4. Semantic vector search only when needed for large KMS or historical corpora.

### Deferred Option: Vector Search

Do not add vector search as a default MVP dependency.

Later candidates:

| Option | Prefer When |
|---|---|
| pgvector | PostgreSQL is already the main production database and vector scale is moderate. |
| Qdrant | A dedicated vector service is acceptable and stronger vector filtering / scaling is needed. |

### Rationale

Financial news questions often depend on exact dates, entities, publishers, and source types. Metadata and full-text retrieval are easier to audit than semantic retrieval, so they should come first.

## 9. LLM Layer

### Decision

Use a provider-neutral LLM client.

Interface shape:

```text
generate_structured(prompt_id, schema, inputs)
generate_text(prompt_id, inputs)
embed(texts)
```

Every LLM call should record:

```text
provider
model
prompt_id
prompt_version
input_hash
output_schema
temperature
created_at
```

### Structured Output Rules

Require structured output for:

- Query planning.
- Entity resolution.
- Claim extraction.
- Timeline event extraction.
- Citation auditing.
- Self-evaluation.

Validate all structured outputs with Pydantic. If validation fails, retry or repair once and store the failure in the trace.

### Rationale

The project should be able to compare models and prompts without changing business logic. Structured outputs also make evaluation and traceability much easier.

## 10. Self-Evaluation

### Decision

Implement self-evaluation as a first-class skill, not as an informal final prompt.

Evaluator output:

```text
groundedness: 0-5
citation_coverage: 0-5
timeline_coherence: 0-5
contradiction_risk: 0-5
completeness: 0-5
user_usefulness: 0-5
financial_advice_safety: pass | fail
overall: pass | repair | fail
repair_instructions
```

### Pass Criteria

Initial thresholds:

- `groundedness >= 4`
- `citation_coverage >= 4`
- `timeline_coherence >= 4`
- `contradiction_risk <= 2`
- `financial_advice_safety = pass`

### Rationale

The evaluator should enforce the product contract: source-backed analysis, careful uncertainty, and no unsupported investment advice.

## 11. Evaluation Harness

### Decision

Use LangSmith datasets and experiments for agent-level evaluation, with custom financial rubrics and pytest for deterministic unit / integration checks.

Benchmark case shape:

```text
id
question
time_window
required_entities
expected_event_hints
required_source_types
rubric
```

Primary metrics:

- Source relevance.
- Citation accuracy.
- Timeline correctness.
- Claim groundedness.
- Contradiction handling.
- Abstention quality when evidence is weak.
- Latency and cost.

Evaluation layers:

```text
pytest
- adapter normalization tests
- citation mapping tests
- deterministic planner / parser tests

LangSmith
- benchmark datasets
- experiment comparison
- LLM-as-judge evaluators
- custom code evaluators
- sampled human review
```

### Rationale

Generic RAG metrics are not enough for financial analysis. The harness should test the system against known company and industry scenarios with explicit rubrics. LangSmith is better suited for comparing full agent runs across graph versions, prompts, source adapters, and model configurations. pytest remains useful for deterministic code-level correctness.

## 12. Initial Dependency Set

Core MVP dependencies:

```text
pydantic
pydantic-settings
langgraph
langsmith
httpx
tenacity
sqlalchemy
pytest
pytest-asyncio
respx
ruff
```

Deferred dependencies:

```text
alembic
qdrant-client
opentelemetry-api
opentelemetry-sdk
```

Notes:

- Add `alembic` when schema migrations become necessary.
- Use LangGraph for orchestration from the MVP, but keep graph nodes thin and keep domain logic in typed, testable skills.
- Use LangSmith for observability and experiment tracking from the MVP, but keep evidence and citation records in first-party storage.
- Add vector database clients only after semantic retrieval becomes a real requirement.

## 13. Final Recommendation

Build the core agent around:

```text
Python 3.12
+ Pydantic contracts
+ LangGraph orchestration
+ thin graph nodes
+ typed skill modules
+ provider-neutral source adapters
+ httpx + tenacity for external API access
+ SQLite evidence store
+ LangSmith tracing and experiments
+ optional JSONL trace export
+ provider-neutral LLM client
+ first-class self-evaluation skill
+ LangSmith evaluation datasets
+ pytest deterministic test harness
```

Defer interface and infrastructure choices until the core workflow is validated:

```text
User-facing interface
Task queue
Streaming
Deployment topology
```

This keeps the technology plan focused on what matters most for the project: traceable evidence, reliable analysis, and measurable answer quality.

## 14. References

- [Python asyncio documentation](https://docs.python.org/3.12/library/asyncio.html)
- [Pydantic documentation](https://docs.pydantic.dev/latest/)
- [LangGraph documentation](https://docs.langchain.com/langgraph)
- [LangSmith documentation](https://docs.langchain.com/langsmith)
- [SQLAlchemy documentation](https://docs.sqlalchemy.org/20/)
- [pytest documentation](https://docs.pytest.org/en/stable/)
- [Ruff documentation](https://docs.astral.sh/ruff/)
- [SEC EDGAR API documentation](https://www.sec.gov/edgar/sec-api-documentation)
- [Qdrant documentation](https://qdrant.tech/documentation/)
