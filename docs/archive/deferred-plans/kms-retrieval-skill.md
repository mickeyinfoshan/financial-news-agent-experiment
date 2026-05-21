# KMSRetrievalSkill Design

Status: draft

Related docs:

- [Financial News Agent: Rough Plan](../../plans/financial-news-agent-plan.md)
- [QueryPlanningSkill Design](query-planning-skill.md)
- [Core Technology Selection: Financial News Agent](../../plans/core-technology-selection.md)

Reviewed on: 2026-05-20

## 1. Purpose

`KMSRetrievalSkill` retrieves internal knowledge records when the user and run configuration allow it.

It answers:

- Which internal research notes, saved reports, uploaded documents, or prior agent outputs are relevant?
- Which records are accessible to the current user and safe to cite?
- What metadata must be preserved for audit and access control?
- What gaps exist because KMS is disabled, inaccessible, or insufficient?

It should not bypass access control, summarize private content without citation metadata, or blend internal knowledge with public news without source labels.

## 2. Skill vs Node Boundary

`KMSRetrievalSkill` is a reusable skill. It does not know LangGraph state.

`kms_retrieval_node` reads graph state, calls the skill when KMS is enabled, writes KMS candidates and warnings, and emits LangSmith trace metadata.

```text
kms_retrieval_node
- reads: research_plan, source_queries, resolved_entities, user_context
- calls: KMSRetrievalSkill.retrieve(...)
- writes: kms_document_candidates, kms_retrieval_warnings
- routes: usually to evidence_normalization_node

KMSRetrievalSkill
- input: KMSRetrievalRequest
- output: KMSRetrievalResult
- dependencies: KMSAdapter, AccessControlAdapter, optional vector/full-text index
- no direct dependency on LangGraph state
```

## 3. Responsibilities

### In Scope

- Check whether KMS retrieval is enabled for the run.
- Enforce user, tenant, collection, and document access controls through adapters.
- Search internal records by entity, industry, event phrase, date, and document type.
- Return excerpts, metadata, and source URIs suitable for evidence normalization.
- Label internal sources clearly as KMS evidence.
- Report access-denied, disabled, empty-result, and stale-index conditions.

### Out of Scope

- Public web or news retrieval.
- Market data retrieval.
- Final answer generation.
- Permission escalation.
- Changing KMS records.
- Using private records without traceable IDs and access metadata.

## 4. Inputs

### `KMSRetrievalRequest`

```text
KMSRetrievalRequest
- run_id: str
- user_context: UserContext
- source_queries: list[SourceQuery]
- resolved_entities: list[ResolvedEntity]
- time_window: TimeWindow
- kms_policy: KMSPolicy
- max_results_per_query: int
- search_mode: keyword | semantic | hybrid
- as_of_datetime: datetime
```

### Input Field Notes

- `user_context`: contains only the identity and authorization context needed by adapters.
- `kms_policy`: controls allowed collections, citation rules, redaction requirements, and retention settings.
- `source_queries`: only queries where `source_family = kms`.
- `search_mode`: defaults to keyword or hybrid depending on the available KMS index.

## 5. Outputs

### `KMSRetrievalResult`

```text
KMSRetrievalResult
- documents: list[KMSDocumentCandidate]
- query_results: list[KMSQueryResult]
- access_warnings: list[KMSAccessWarning]
- trace: KMSRetrievalTrace
```

### `KMSDocumentCandidate`

```text
KMSDocumentCandidate
- candidate_id: str
- source_query_id: str
- kms_uri: str
- collection: str
- document_id: str
- title: str
- author_or_owner: str | null
- created_at: datetime | null
- updated_at: datetime | null
- retrieved_at: datetime
- entity_ids: list[str]
- excerpt: str
- full_text_available: bool
- permission_scope: str
- redaction_status: none | redacted | required
- raw_payload_hash: str
- rank_score: float
- license_or_policy_metadata: LicenseMetadata
```

## 6. Retrieval Strategy

Run an access-first retrieval pass:

1. Check KMS availability.
   - If disabled, return a structured disabled warning and no documents.
2. Filter source queries.
   - Use only KMS source queries.
3. Resolve access scope.
   - Ask the access-control adapter for allowed collections and redaction rules.
4. Search allowed collections.
   - Use keyword, semantic, or hybrid search based on configured indexes.
5. Apply permission and redaction filters.
   - Drop inaccessible documents; redact excerpts when required.
6. Rank and deduplicate.
   - Prefer entity match, recency, authored research, and high-signal saved reports.
7. Return candidates and warnings.

## 7. Access and Safety Rules

Hard validation:

- Never return a KMS document without an access-checked URI or document ID.
- Never return unredacted text when policy says redaction is required.
- Every result must include collection and permission scope metadata.
- KMS must return empty results when disabled, not silently skip with no warning.

Soft validation:

- Warn when KMS index freshness is unknown.
- Warn when search is limited to metadata only.
- Warn when policy allows retrieval but disallows final-answer citation.
- Warn when KMS context contradicts public evidence so synthesis can inspect it.

## 8. Traceability

`KMSRetrievalSkill` should emit `KMSRetrievalTrace`:

```text
KMSRetrievalTrace
- skill_name
- skill_version
- request_hash
- result_hash
- kms_adapter_name
- access_policy_hash
- allowed_collections_count
- denied_collections_count
- retrieved_count
- redacted_count
- validation_warnings
```

LangSmith trace should include:

- Node name: `kms_retrieval_node`.
- Skill name: `KMSRetrievalSkill`.
- KMS enabled / disabled status.
- Access policy hash, not raw credentials.
- Result counts and redaction counts.

## 9. Examples

### Example 1: Internal Research Request

Question:

```text
What does our internal research say about cloud capex?
```

Expected behavior:

- Search KMS collections allowed for the user.
- Return internal notes tagged to cloud infrastructure, hyperscalers, and capex.
- Preserve KMS URIs and permission scope for later citations.

### Example 2: KMS Disabled

Expected behavior:

- Return no documents.
- Add a warning that KMS was requested but disabled.
- Allow the graph to continue with public sources if available.

## 10. Testing Plan

Unit tests:

- Disabled KMS returns explicit warning.
- Inaccessible documents are filtered.
- Redaction policy is enforced.
- Query with no KMS source family returns empty result with no provider call.
- Duplicate KMS records collapse by document ID and excerpt hash.

Benchmark metrics:

- Access-control correctness.
- KMS source relevance.
- Redaction compliance.
- Trace completeness.
- Stale-index detection.

## 11. Implementation Notes

Suggested module layout:

```text
src/financial_news_agent/skills/kms_retrieval.py
src/financial_news_agent/adapters/kms/base.py
src/financial_news_agent/adapters/kms/mock.py
src/financial_news_agent/models/kms.py
tests/unit/skills/test_kms_retrieval.py
```

Suggested public interface:

```text
class KMSRetrievalSkill:
    async def retrieve(self, request: KMSRetrievalRequest) -> KMSRetrievalResult:
        ...
```
