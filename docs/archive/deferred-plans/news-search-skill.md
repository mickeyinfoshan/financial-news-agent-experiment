# NewsSearchSkill Design

Status: draft

Related docs:

- [Financial News Agent: Rough Plan](../../plans/financial-news-agent-plan.md)
- [QueryPlanningSkill Design](query-planning-skill.md)
- [Core Technology Selection: Financial News Agent](../../plans/core-technology-selection.md)
- [Architecture Decision: Skills vs Multi-Agent](../../plans/architecture-decision-skills-vs-multiagent.md)

Reviewed on: 2026-05-20

## 1. Purpose

`NewsSearchSkill` turns provider-neutral `SourceQuery` objects into ranked financial news evidence candidates.

It answers:

- Which recent or historical news items are relevant to the research plan?
- Which publishers, timestamps, tickers, and event phrases support each result?
- Which records should be normalized into `EvidenceRecord` objects?
- Which search gaps, provider failures, or licensing constraints should downstream nodes know about?

It should not build the final storyline, decide market impact, generate the final answer, or audit answer citations.

## 2. Skill vs Node Boundary

`NewsSearchSkill` is a reusable skill. It does not know LangGraph state.

`news_retrieval_node` is the LangGraph node. It reads graph state, calls `NewsSearchSkill`, writes retrieved documents and retrieval metadata back to graph state, and emits LangSmith trace metadata.

```text
news_retrieval_node
- reads: research_plan, source_queries, resolved_entities, run_config
- calls: NewsSearchSkill.search(...)
- writes: raw_news_items, retrieval_warnings, source_query_results
- routes: usually to evidence_normalization_node

NewsSearchSkill
- input: NewsSearchRequest
- output: NewsSearchResult
- dependencies: list[NewsSourceAdapter], optional local evidence index, clock
- no direct dependency on LangGraph state
```

## 3. Responsibilities

### In Scope

- Translate provider-neutral source queries into adapter calls.
- Search across configured financial news providers.
- Search recent and historical windows.
- Retrieve publisher, URL, title, body or excerpt, tickers, industries, and timestamps.
- Deduplicate near-identical syndicated articles.
- Rank results by relevance, freshness, source quality, and entity match.
- Preserve provider metadata and license metadata.
- Report partial failures and coverage gaps.
- Return records suitable for evidence normalization.

### Out of Scope

- Final entity resolution.
- Market price retrieval.
- KMS document retrieval.
- Claim extraction.
- Timeline event clustering.
- Future impact analysis.
- Final citation auditing.

## 4. Inputs

### `NewsSearchRequest`

```text
NewsSearchRequest
- run_id: str
- source_queries: list[SourceQuery]
- resolved_entities: list[ResolvedEntity]
- time_window: TimeWindow
- max_results_per_query: int
- source_policy: SourcePolicy
- include_full_text: bool
- search_local_cache: bool
- as_of_date: date
```

### Input Field Notes

- `source_queries`: only queries where `source_family = financial_news`.
- `resolved_entities`: ticker and canonical company names from `EntityResolutionSkill`.
- `source_policy`: allowlist / blocklist for providers, publishers, geographies, and license classes.
- `include_full_text`: when false, adapters may return metadata plus excerpts only.
- `search_local_cache`: enables first-party evidence reuse before or after remote provider search.

## 5. Outputs

### `NewsSearchResult`

```text
NewsSearchResult
- results: list[NewsDocumentCandidate]
- query_results: list[NewsQueryResult]
- retrieval_warnings: list[RetrievalWarning]
- coverage_summary: NewsCoverageSummary
- trace: NewsSearchTrace
```

### `NewsDocumentCandidate`

```text
NewsDocumentCandidate
- candidate_id: str
- source_query_id: str
- provider: str
- provider_document_id: str | null
- publisher: str
- title: str
- url: str | null
- published_at: datetime
- retrieved_at: datetime
- author: str | null
- tickers: list[str]
- entity_ids: list[str]
- industries: list[str]
- geography: list[str]
- excerpt: str
- full_text: str | null
- raw_payload_hash: str
- canonical_url_hash: str | null
- license_metadata: LicenseMetadata
- rank_score: float
- rank_features: NewsRankFeatures
```

### `NewsQueryResult`

```text
NewsQueryResult
- source_query_id: str
- provider: str
- query_text: str
- requested_window: TimeWindow
- returned_count: int
- retained_count: int
- provider_latency_ms: int
- status: success | partial | failed
- failure_reason: str | null
```

## 6. Search Strategy

Run a layered search pass:

1. Validate source queries.
   - Drop or warn on non-news source families.
   - Ensure each query has an entity, industry, or explicit event phrase.
2. Build provider requests.
   - Translate neutral queries into provider-specific parameters.
   - Include ticker, canonical company name, date range, geography, and event phrases when supported.
3. Query local cache when enabled.
   - Reuse already-stored evidence if it matches the query and freshness requirement.
4. Query remote providers.
   - Execute independent provider calls concurrently with per-provider timeout and retry policies.
5. Normalize provider responses into `NewsDocumentCandidate`.
6. Deduplicate.
   - Prefer canonical URL, provider document ID, title hash, and near-duplicate title / timestamp matching.
7. Rank.
   - Score relevance to entity, timeframe, query intent, source quality, and novelty.
8. Return results and coverage gaps.

## 7. Ranking Rules

Rank each retained item with transparent features:

```text
NewsRankFeatures
- entity_match_score: float
- ticker_match_score: float
- title_relevance_score: float
- excerpt_relevance_score: float
- freshness_score: float
- source_quality_score: float
- primary_source_bonus: float
- duplicate_penalty: float
- historical_context_bonus: float
```

Suggested defaults:

- Prefer articles with explicit ticker or canonical company matches.
- Prefer primary-source or high-quality publisher coverage for factual claims.
- Penalize syndicated duplicates and thin market recap articles.
- Keep at least a small number of older contextual articles when the plan asks for historical storyline.
- Do not discard contradictory articles only because they disagree with dominant coverage.

## 8. Provider Adapter Contract

Each provider should implement:

```text
class NewsSourceAdapter:
    async def search(self, request: ProviderNewsSearchRequest) -> ProviderNewsSearchResponse:
        ...
```

Provider response fields should include:

```text
provider
raw_source_id
title
url
publisher
author
published_at
excerpt
full_text
tickers
topics
raw_payload
license_metadata
```

Adapters should not produce final `EvidenceRecord` objects. They return provider-normalized documents; the evidence normalization step owns final evidence records.

## 9. Validation Rules

Hard validation:

- Every source query must have `source_family = financial_news`.
- `time_window.start_date <= time_window.end_date`.
- `max_results_per_query > 0`.
- Returned `published_at` must be present unless provider metadata is explicitly marked incomplete.
- Every candidate must include at least one of URL, provider document ID, or raw payload hash.

Soft validation:

- Warn if fewer than the requested minimum items are found.
- Warn if all retained results come from one publisher.
- Warn if results cover only one side of a clearly controversial event.
- Warn if the provider license does not allow text retention.

## 10. Traceability

`NewsSearchSkill` should emit `NewsSearchTrace`:

```text
NewsSearchTrace
- skill_name
- skill_version
- provider_names
- source_query_ids
- request_hash
- result_hash
- started_at
- completed_at
- total_latency_ms
- provider_statuses
- deduped_count
- retained_count
- validation_warnings
```

LangSmith trace should include:

- Node name: `news_retrieval_node`.
- Skill name: `NewsSearchSkill`.
- Provider calls and latency.
- Query IDs and result counts.
- Deduplication counts.
- Coverage warnings.

## 11. Examples

### Example 1: Company Recent News

Input source query:

```text
query_text: Nvidia recent earnings guidance AI chip demand
entity_refs: [Nvidia]
time_window: last 30 days
```

Expected behavior:

- Search ticker and company-name variants.
- Prefer articles with explicit Nvidia / NVDA references.
- Retain earnings, guidance, AI chip demand, supply chain, and stock move coverage.
- Report if only general market recap articles are found.

### Example 2: Industry Trend

Input source query:

```text
query_text: renewable energy sector pressure rates policy demand
industry_refs: [renewable energy]
```

Expected behavior:

- Search industry phrases and major segment phrases such as solar, wind, clean power, utilities.
- Keep multiple publishers and geographies when available.
- Preserve policy, rates, demand, and company-level examples for later synthesis.

## 12. Testing Plan

Unit tests:

- Non-news source query is rejected or ignored with warning.
- Duplicate URLs collapse to one retained candidate.
- Provider failure produces partial result instead of throwing away successful providers.
- Disabled full text does not store full article text.
- Ranking favors exact ticker matches over vague sector recaps.

Integration tests:

- Mock provider returns deterministic company news.
- Mock provider returns duplicated syndicated articles.
- Mock provider returns no results for an obscure entity.
- Local cache search returns previously stored evidence.

Benchmark metrics:

- Source relevance.
- Entity match precision.
- Duplicate removal accuracy.
- Coverage diversity.
- Retrieval latency.
- Provider failure resilience.

## 13. Implementation Notes

Suggested module layout:

```text
src/financial_news_agent/skills/news_search.py
src/financial_news_agent/adapters/news/base.py
src/financial_news_agent/adapters/news/mock.py
src/financial_news_agent/models/sources.py
tests/unit/skills/test_news_search.py
tests/integration/adapters/test_mock_news_adapter.py
```

Suggested public interface:

```text
class NewsSearchSkill:
    async def search(self, request: NewsSearchRequest) -> NewsSearchResult:
        ...
```
