# LangGraph Workflow Design

Status: draft

Related docs:

- [Financial News Agent: Rough Plan](../../plans/financial-news-agent-plan.md)
- [Core Technology Selection: Financial News Agent](../../plans/core-technology-selection.md)
- [Architecture Decision: Skills vs Multi-Agent](../../plans/architecture-decision-skills-vs-multiagent.md)

Reviewed on: 2026-05-20

## 1. Purpose

This document turns the rough architecture into an executable LangGraph workflow design.

It defines:

- The graph state contract.
- Node responsibilities.
- Skill call boundaries.
- Parallel retrieval flow.
- Evidence normalization and persistence points.
- Repair routing.
- Trace and failure handling.

The graph owns orchestration. Skills own reusable capability logic. Adapters own provider-specific external access.

## 2. Workflow Shape

MVP graph:

```text
user_question
  -> query_planning_node
  -> entity_resolution_node
  -> retrieval fan-out:
       news_retrieval_node
       market_data_retrieval_node
       kms_retrieval_node
  -> evidence_normalization_node
  -> evidence_synthesis_node
  -> impact_analysis_node
  -> answer_generation_node
  -> evidence_audit_node
  -> answer_evaluation_node
  -> finish_or_repair
```

Retrieval nodes should run in parallel when their source families are enabled and required by the plan. KMS retrieval should be skipped with an explicit warning when KMS is disabled.

## 3. Graph State

Use a typed state model. Avoid passing loose dictionaries between nodes.

```text
FinancialNewsAgentState
- run_id: str
- user_question: str
- as_of_datetime: datetime
- user_context: UserContext | null
- run_config: RunConfig
- conversation_context: list[ConversationTurn]
- research_plan: ResearchPlan | null
- resolved_entities: list[ResolvedEntity]
- source_queries: list[SourceQuery]
- raw_news_items: list[NewsDocumentCandidate]
- market_data_snapshots: list[MarketDataSnapshot]
- kms_document_candidates: list[KMSDocumentCandidate]
- evidence_records: list[EvidenceRecord]
- normalized_claims: list[NormalizedClaim]
- timeline_events: list[TimelineEvent]
- storyline_factors: list[StorylineFactor]
- impact_assessments: list[ImpactAssessment]
- draft_answer: DraftAnswer | null
- answer_claims: list[AnswerClaim]
- citations: list[SourceCitation]
- evidence_audit_result: EvidenceAuditResult | null
- evaluation_result: EvaluationResult | null
- warnings: list[RunWarning]
- repair_context: RepairContext | null
- repair_count: int
- trace_ids: AgentTraceIds
```

State update rules:

- Nodes should return partial updates, not mutate shared state in place.
- Every node output should validate with Pydantic before graph state is updated.
- A node may append warnings but should not silently swallow required-source failures.
- Evidence records and citations should use stable IDs scoped to `run_id`.

## 4. Node Contracts

### `query_planning_node`

Reads:

```text
user_question, as_of_datetime, conversation_context, run_config, repair_context
```

Calls:

```text
QueryPlanningSkill.plan(...)
```

Writes:

```text
research_plan, source_queries, warnings
```

Failure behavior:

- If planning hard-fails, return an insufficiently scoped plan and route to final limited answer.
- If repair context exists, preserve the original question and add targeted retrieval or synthesis requirements.

### `entity_resolution_node`

Reads:

```text
research_plan, run_config
```

Calls:

```text
EntityResolutionSkill.resolve(...)
```

Writes:

```text
resolved_entities, warnings
```

Failure behavior:

- If an entity is ambiguous but searchable, continue with warnings.
- If the question requires market data and no market-resolvable entity exists, route to limited answer or clarification.

### Retrieval Nodes

`news_retrieval_node` calls `NewsSearchSkill.search`.

`market_data_retrieval_node` calls `MarketDataSkill.retrieve`.

`kms_retrieval_node` calls `KMSRetrievalSkill.retrieve`.

Shared behavior:

- Read `research_plan`, `source_queries`, `resolved_entities`, and `run_config`.
- Write source-specific candidates plus retrieval warnings.
- Do not normalize final evidence records directly; leave that to `evidence_normalization_node`.
- Return partial success when one provider fails but another succeeds.

### `evidence_normalization_node`

Reads:

```text
raw_news_items, market_data_snapshots, kms_document_candidates
```

Writes:

```text
evidence_records
```

Responsibilities:

- Convert every source candidate into `EvidenceRecord`.
- Compute content hashes.
- Apply source-type labels.
- Persist records to first-party storage before synthesis.
- Preserve license and access metadata.

This node may use deterministic helpers rather than a skill when normalization is mostly mechanical.

### `evidence_synthesis_node`

Calls:

```text
EvidenceSynthesisSkill.synthesize(...)
```

Writes:

```text
normalized_claims, timeline_events, storyline_factors, contradiction_flags, evidence_gaps
```

Failure behavior:

- If evidence is thin, produce explicit evidence gaps instead of inventing a storyline.

### `impact_analysis_node`

Calls:

```text
ImpactAnalysisSkill.analyze(...)
```

Writes:

```text
impact_assessments, risk_factors, counter_signals, caveats
```

Failure behavior:

- If forward-looking evidence is insufficient, write caveats and keep impact direction uncertain.

### `answer_generation_node`

Reads:

```text
research_plan, resolved_entities, timeline_events, storyline_factors, impact_assessments, evidence_records
```

Writes:

```text
draft_answer, answer_claims, citations
```

Responsibilities:

- Generate the user-facing answer structure.
- Produce claim inventory and citation mappings with the answer.
- Use source IDs rather than raw URLs inside internal claim maps.
- Separate facts, inferences, forecasts, and caveats.

### `evidence_audit_node`

Calls:

```text
EvidenceAuditSkill.audit(...)
```

Writes:

```text
evidence_audit_result, repair_recommendations
```

Failure behavior:

- If unsupported major claims exist, route to evaluation with clear repair recommendations.
- Do not directly edit the answer; answer generation owns rewrites.

### `answer_evaluation_node`

Calls:

```text
AnswerCriticSkill.evaluate(...)
```

Writes:

```text
evaluation_result, repair_context
```

Failure behavior:

- `overall = pass`: return final answer.
- `overall = repair` and `repair_count < max_repair_count`: route to `query_planning_node`.
- `overall = fail` or repair budget exhausted: return limited answer with explicit limitations.

## 5. Conditional Routing

Use one repair loop for MVP.

```text
max_repair_count = 1
```

Routing function:

```text
if evaluation_result.overall == "pass":
    return "final_response"
if evaluation_result.overall == "repair" and repair_count < max_repair_count:
    return "query_planning_node"
return "limited_response"
```

Repair context should include:

```text
RepairContext
- repair_count: int
- failed_scores: list[str]
- target_nodes: list[str]
- missing_source_families: list[SourceFamily]
- unsupported_claim_ids: list[str]
- retrieval_hints: list[str]
- rewrite_instructions: list[str]
```

## 6. Parallelism

Parallelize only source retrieval in the MVP:

- News retrieval can run independently after entity resolution.
- Market data retrieval can run independently after entity resolution.
- KMS retrieval can run independently after entity resolution and access-policy setup.

Do not parallelize synthesis, impact analysis, answer generation, audit, or evaluation in the MVP. These steps depend on the full evidence set and should stay sequential for traceability.

## 7. Persistence Points

Persist after these nodes:

```text
query_planning_node -> source_queries
retrieval nodes -> source query results and raw provider hashes
evidence_normalization_node -> evidence_records
evidence_synthesis_node -> normalized_claims and timeline_events
answer_generation_node -> answer_claims and citations
evidence_audit_node -> audit findings
answer_evaluation_node -> evaluator scores
```

Persistence should happen in first-party storage. LangSmith traces are observability, not the evidence store.

## 8. Failure Handling

Use typed warnings instead of free-form logs:

```text
RunWarning
- warning_id: str
- node_name: str
- severity: info | warning | error
- code: str
- message: str
- source_query_id: str | null
- provider: str | null
- recoverable: bool
```

Failure rules:

- A single provider failure should not fail the run if enough evidence remains.
- Missing required market data should downgrade confidence and may trigger repair.
- KMS access denial should be explicit but not fatal when public sources are enough.
- Unsupported claims after repair should produce a limited answer, not an overconfident answer.

## 9. Trace Events

Every node should emit:

```text
node_started
node_completed
node_failed
node_validation_failed
```

Every skill call should emit:

```text
skill_started
skill_completed
skill_failed
skill_validation_failed
```

Important trace fields:

```text
run_id
node_name
skill_name
prompt_id
prompt_version
input_hash
output_hash
schema_version
latency_ms
token_usage
provider_names
warning_count
```

## 10. Testing Plan

Unit tests:

- Each node converts state into the correct skill request.
- Each node validates skill output before updating state.
- Conditional routing respects pass, repair, fail, and repair budget.
- KMS disabled path returns explicit warning and continues.
- Provider partial failure still creates retrievable warnings.

Integration tests:

- Full mock graph answers a company-news query.
- Full mock graph routes through one repair loop when citation audit fails.
- Insufficient evidence produces limited answer.
- Ambiguous entity produces warning and safe fallback.

## 11. Implementation Notes

Suggested module layout:

```text
src/financial_news_agent/graph/state.py
src/financial_news_agent/graph/workflow.py
src/financial_news_agent/graph/nodes/query_planning.py
src/financial_news_agent/graph/nodes/entity_resolution.py
src/financial_news_agent/graph/nodes/retrieval.py
src/financial_news_agent/graph/nodes/evidence_normalization.py
src/financial_news_agent/graph/nodes/evidence_synthesis.py
src/financial_news_agent/graph/nodes/impact_analysis.py
src/financial_news_agent/graph/nodes/answer_generation.py
src/financial_news_agent/graph/nodes/evidence_audit.py
src/financial_news_agent/graph/nodes/answer_evaluation.py
tests/unit/graph/
tests/integration/test_mock_graph.py
```

Start with deterministic mock adapters and a mock LLM client before connecting real providers.
