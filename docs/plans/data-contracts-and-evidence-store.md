# Data Contracts and Evidence Store Design

Status: draft

Related docs:

- [Financial News Agent: Rough Plan](financial-news-agent-plan.md)
- [LangGraph Workflow Design](langgraph-workflow-design.md)
- [Core Technology Selection: Financial News Agent](core-technology-selection.md)

Reviewed on: 2026-05-20

## 1. Purpose

This document turns the rough traceability design into concrete data contracts and a first-party evidence store plan.

The system needs two separate trace layers:

- First-party evidence store: source of truth for source records, claims, citations, evaluator output, and auditability.
- LangSmith traces: observability for graph execution, model calls, latency, errors, and experiment comparison.

LangSmith should never be the only place where evidence, source hashes, or citation mappings live.

## 2. Contract Principles

Use Pydantic models for every important internal boundary.

Rules:

- Prefer explicit models over loose dictionaries.
- Include `run_id` on persisted run-scoped records.
- Include stable IDs for evidence, claims, events, citations, and evaluations.
- Include hashes for raw payloads and generated outputs.
- Keep provider-specific raw payloads separate from normalized records.
- Preserve license, access-control, and retention metadata.
- Separate factual claims from inferences and forecasts.

## 3. ID Strategy

Recommended IDs:

```text
run_id: run_<ulid>
source_query_id: sq_<ulid>
evidence_id: ev_<source_type>_<short_hash>
claim_id: cl_<ulid>
event_id: evt_<ulid>
citation_id: cit_<ulid>
evaluation_id: eval_<ulid>
```

Hash inputs:

- `raw_payload_hash`: hash of provider raw payload or canonical serialized body.
- `raw_text_hash`: hash of retained article / document text.
- `normalized_hash`: hash of normalized evidence fields.
- `answer_hash`: hash of final answer text.

Use deterministic hashes for source identity where possible, but keep ULIDs for run-local generated artifacts.

## 4. Core Models

### `AgentRun`

```text
AgentRun
- run_id: str
- user_question: str
- normalized_question: str | null
- as_of_datetime: datetime
- status: started | completed | limited | failed
- repair_count: int
- created_at: datetime
- completed_at: datetime | null
- config_hash: str
- langsmith_run_id: str | null
```

### `SourceQueryRecord`

```text
SourceQueryRecord
- source_query_id: str
- run_id: str
- source_family: SourceFamily
- query_text: str
- entity_ids: list[str]
- industry_refs: list[str]
- time_window_start: date
- time_window_end: date
- priority: high | medium | low
- expected_signal: str
- created_by_node: str
```

### `EvidenceRecord`

```text
EvidenceRecord
- evidence_id: str
- run_id: str
- source_query_id: str | null
- source_type: news | market_data | kms | filing | transcript | press_release | macro_data
- source_name: str
- provider: str
- provider_record_id: str | null
- url_or_uri: str | null
- title: str | null
- author_or_publisher: str | null
- published_at: datetime | null
- retrieved_at: datetime
- entity_ids: list[str]
- geography: list[str]
- excerpt: str
- retained_text_ref: str | null
- raw_payload_hash: str
- raw_text_hash: str | null
- credibility_score: float | null
- license_metadata: LicenseMetadata
- access_metadata: AccessMetadata | null
- quality_flags: list[str]
```

Do not require full text in `EvidenceRecord`. Some licenses may allow only excerpts and metadata.

### `NormalizedClaim`

```text
NormalizedClaim
- claim_id: str
- run_id: str
- claim_text: str
- claim_type: fact | inference | market_data | source_opinion | forecast | caveat
- entity_ids: list[str]
- event_id: str | null
- evidence_ids: list[str]
- confidence: float
- extraction_method: rule | llm | hybrid
- created_at: datetime
```

### `TimelineEvent`

```text
TimelineEvent
- event_id: str
- run_id: str
- event_date: date | null
- event_time_precision: exact | day | week | month | unknown
- event_type: str
- title: str
- summary: str
- entity_ids: list[str]
- supporting_evidence_ids: list[str]
- conflicting_evidence_ids: list[str]
- confidence: float
- importance_score: float
```

### `AnswerClaim`

```text
AnswerClaim
- answer_claim_id: str
- run_id: str
- claim_text: str
- claim_type: fact | inference | forecast | caveat | opinion
- answer_section: executive_summary | what_happened | why_it_matters | future_impact | caveats | sources
- evidence_ids: list[str]
- confidence: float
- reasoning_note: str | null
```

### `SourceCitation`

```text
SourceCitation
- citation_id: str
- run_id: str
- answer_claim_id: str
- evidence_id: str
- citation_label: str
- answer_span_start: int | null
- answer_span_end: int | null
- support_level: direct | indirect | background | weak
```

### `EvaluationResultRecord`

```text
EvaluationResultRecord
- evaluation_id: str
- run_id: str
- groundedness: int
- citation_coverage: int
- timeline_coherence: int
- contradiction_risk: int
- completeness: int
- user_usefulness: int
- financial_advice_safety: pass | fail
- overall: pass | repair | fail
- repair_instructions_json: str
- evaluator_trace_hash: str
- created_at: datetime
```

## 5. SQLite MVP Schema

Start with SQLite and SQLAlchemy. Store list fields as JSON for MVP, then normalize later only where query patterns demand it.

Tables:

```text
agent_runs
source_queries
provider_calls
evidence_records
normalized_claims
timeline_events
impact_assessments
draft_answers
answer_claims
source_citations
evidence_audits
evaluation_results
run_warnings
```

Recommended indexes:

```text
agent_runs(run_id)
source_queries(run_id)
evidence_records(run_id)
evidence_records(source_type)
evidence_records(provider)
evidence_records(published_at)
evidence_records(raw_payload_hash)
normalized_claims(run_id)
timeline_events(run_id, event_date)
answer_claims(run_id)
source_citations(run_id, answer_claim_id)
evaluation_results(run_id)
run_warnings(run_id, severity)
```

## 6. Evidence Lifecycle

```text
provider raw response
  -> provider candidate
  -> evidence normalization
  -> EvidenceRecord persisted
  -> claim extraction
  -> NormalizedClaim persisted
  -> timeline event construction
  -> AnswerClaim and SourceCitation persisted
  -> EvidenceAuditResult persisted
  -> EvaluationResult persisted
```

Persistence rule:

- Persist source evidence before using it for answer generation.
- Persist final answer claims and citations before evaluation.
- Persist failed audits and failed evaluations; they are useful regression data.

## 7. License and Access Metadata

### `LicenseMetadata`

```text
LicenseMetadata
- license_type: public | provider_terms | internal | unknown
- can_store_full_text: bool
- can_quote: bool
- can_show_url: bool
- attribution_required: bool
- retention_days: int | null
- notes: str | null
```

### `AccessMetadata`

```text
AccessMetadata
- source_visibility: public | internal | restricted
- permission_scope: str | null
- redaction_status: none | redacted | required
- kms_collection: str | null
- policy_hash: str | null
```

The answer generator must respect these fields when creating source tables and citations.

## 8. Validation Rules

Hard validation:

- Every `AnswerClaim.evidence_ids` entry must exist in `evidence_records`.
- Every `SourceCitation.evidence_id` must exist.
- Every persisted evidence record must include `retrieved_at`, `provider`, and `raw_payload_hash`.
- Every retained KMS record must include access metadata.
- Every evaluation result must be tied to a persisted draft or final answer.

Soft validation:

- Warn when an answer section has claims but no citations.
- Warn when evidence records lack publication dates.
- Warn when all evidence comes from one provider.
- Warn when license metadata is unknown.

## 9. JSONL Export

Keep JSONL export as a debugging and benchmark artifact:

```text
artifacts/runs/<run_id>/run.jsonl
artifacts/runs/<run_id>/evidence.jsonl
artifacts/runs/<run_id>/claims.jsonl
artifacts/runs/<run_id>/evaluation.jsonl
```

JSONL export should be generated from the first-party store, not used as the source of truth.

## 10. Testing Plan

Unit tests:

- Pydantic models reject invalid IDs, score ranges, and missing required metadata.
- Citation validation fails when evidence IDs do not exist.
- KMS evidence requires access metadata.
- License metadata controls whether full text can be retained.
- Hash generation is deterministic.

Integration tests:

- Mock retrieval writes evidence records to SQLite.
- Answer generation writes answer claims and citations.
- Evaluation writes scores tied to the same run.
- JSONL export matches persisted records.

## 11. Implementation Notes

Suggested module layout:

```text
src/financial_news_agent/models/
src/financial_news_agent/storage/schema.py
src/financial_news_agent/storage/repository.py
src/financial_news_agent/storage/sqlite.py
src/financial_news_agent/storage/jsonl_export.py
tests/unit/models/
tests/unit/storage/
tests/integration/test_evidence_store.py
```

Keep storage repository methods narrow:

```text
create_run
save_source_queries
save_provider_call
save_evidence_records
save_timeline_events
save_answer_claims
save_citations
save_evidence_audit
save_evaluation_result
load_run_bundle
```
