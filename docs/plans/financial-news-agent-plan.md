# Financial News Agent: Rough Plan

## 1. Goal

Build an agentic system that answers questions about a public company, stock, or industry by searching recent and historical financial news, combining it with structured market / company APIs and optional KMS knowledge, then producing a traceable storyline and future impact analysis.

The system should optimize for:

- Traceability: every important statement is linked to source documents, API snapshots, or KMS records.
- Analytical quality: the response is not only retrieved, but structured into a coherent timeline, causal storyline, and impact assessment.
- Self-evaluation: each answer is checked by an evaluator before being returned.
- Repeatable evaluation: an evaluation harness can test agent behavior across known query sets.

## 2. Target User Flow

1. User asks a question, for example:
   - "What happened to Nvidia over the last month?"
   - "Why is the renewable energy sector under pressure?"
   - "What is the future impact of recent banking regulation news?"
2. Agent resolves the target entity:
   - Company, ticker, sector, geography, timeframe, and question intent.
3. Agent gathers evidence:
   - Recent financial news.
   - Historical related news.
   - Market / fundamentals API data if needed.
   - Internal KMS records if available.
4. Agent builds an evidence graph:
   - Events, dates, entities, claims, source links, source credibility, and supporting snippets.
5. Agent generates the response:
   - Short answer.
   - Storyline / timeline.
   - Drivers and counter-drivers.
   - Future impact analysis.
   - Confidence and caveats.
   - Full citations / trace IDs.
6. Agent runs self-evaluation:
   - Checks grounding, citation coverage, contradiction risk, completeness, and answer usefulness.
7. If the answer passes quality threshold, return it.
   - If it fails, the agent performs one repair loop: retrieve more evidence, revise, and re-evaluate.

## 3. Proposed Architecture

Architecture choice note: use LangGraph as the MVP orchestration framework, with thin graph nodes calling reusable typed skills. LangSmith is used for observability and evaluation. See [Architecture Decision: Skills vs Multi-Agent](architecture-decision-skills-vs-multiagent.md), [Core Technology Selection: Financial News Agent](core-technology-selection.md), and [LangGraph Workflow Design](langgraph-workflow-design.md).

```mermaid
flowchart TD
    U["User Question"]
    subgraph LG["LangGraph StateGraph"]
    QP["Query Planning Node"] --> ER["Entity Resolution Node"]
    ER --> RN["News Retrieval Node"]
    ER --> RM["Market Data Retrieval Node"]
    ER --> RK["KMS Retrieval Node"]
    RN --> EN["Evidence Normalization Node"]
    RM --> EN
    RK --> EN
    EN --> TB["Evidence Synthesis / Timeline Node"]
    TB --> IA["Impact Analysis Node"]
    IA --> AG["Answer Generation Node"]
    AG --> EA["Evidence Audit Node"]
    EA --> EV["Answer Critic Node"]
    EV -->|pass| R["Final Response"]
    EV -->|repair needed| QP
    end
    U --> QP
    subgraph SK["Reusable Skills / Adapters"]
    QPS["QueryPlanningSkill"]
    ERS["EntityResolutionSkill"]
    NSS["NewsSearchSkill"]
    MDS["MarketDataSkill"]
    KMS["KMSRetrievalSkill"]
    ESS["EvidenceSynthesisSkill"]
    IAS["ImpactAnalysisSkill"]
    EAS["EvidenceAuditSkill"]
    ACS["AnswerCriticSkill"]
    end
    QP -. calls .-> QPS
    ER -. calls .-> ERS
    RN -. calls .-> NSS
    RM -. calls .-> MDS
    RK -. calls .-> KMS
    TB -. calls .-> ESS
    IA -. calls .-> IAS
    EA -. calls .-> EAS
    EV -. calls .-> ACS
    EN -. persists evidence .-> DB["First-Party Evidence DB"]
    DB -. provides persisted evidence .-> TB
    LG -. traces .-> LS["LangSmith Observability & Evaluation"]
```

### Core Components

- LangGraph StateGraph: owns workflow state, node execution, conditional repair edges, and checkpoint-friendly orchestration.
- Graph Nodes: thin execution steps that read graph state, call skills / adapters / LLM clients, and write validated state updates.
- Skills: reusable capability modules such as query planning, entity resolution, news search, market data retrieval, KMS retrieval, evidence synthesis, impact analysis, evidence audit, and answer critique. Skills should not own graph routing or graph state transitions.
- Source Adapters: fetch news, market data, filings, and KMS records through separate provider-neutral adapters.
- Evidence Normalizer / Store: normalizes raw documents and API responses into traceable records, then persists them in the first-party evidence database.
- Timeline Builder: groups evidence into dated events and removes duplicates.
- Analysis Generator: produces storyline, impact analysis, risks, and caveats.
- Answer Evaluator: verifies grounding, citation coverage, consistency, usefulness, and financial safety.
- LangSmith: captures graph traces, debugging context, datasets, experiments, and evaluator runs.

## 4. Candidate Data Sources

### News Sources

- Financial news APIs such as Finnhub, Polygon, Alpha Vantage, NewsAPI, GDELT, or provider-specific feeds.
- RSS feeds from trusted publishers where license terms allow.
- SEC / company announcement feeds for primary-source confirmation.
- Earnings call transcripts and press releases if available.

### Structured APIs

- Stock price and volume data.
- Fundamentals and earnings calendar.
- Analyst ratings or estimates if licensed.
- Sector / industry classification.
- Macro indicators where industry analysis needs broader context.

### KMS Sources

- Internal company research notes.
- Saved analyst memos.
- Prior agent reports.
- User-uploaded documents.
- Domain-specific policy or compliance notes.

## 5. Traceability Design

Detailed contract and storage plan: [Data Contracts and Evidence Store Design](data-contracts-and-evidence-store.md).

Every source item should become a structured evidence record:

```text
EvidenceRecord
- id
- source_type: news | api | kms | filing | transcript
- source_name
- url_or_uri
- published_at
- retrieved_at
- entity_ids
- title
- author_or_publisher
- raw_text_hash
- excerpt
- normalized_claims
- credibility_score
- license_metadata
```

Every generated claim in the final answer should map back to evidence:

```text
AnswerClaim
- claim_text
- claim_type: fact | inference | forecast | caveat
- evidence_ids
- confidence
- reasoning_note
```

The final response should include:

- Inline citations for factual claims.
- A source table or appendix with source IDs.
- Clear separation between facts, inference, and forward-looking analysis.
- Retrieval metadata: query terms, time window, and source families used.

## 6. Agent Skills

Recommended skills to implement as reusable modules:

- QueryPlanningSkill: converts a raw user question into a structured research plan. See [QueryPlanningSkill Design](query-planning-skill.md).
- EntityResolutionSkill: resolves company names, tickers, peers, and industry labels. See [EntityResolutionSkill Design](entity-resolution-skill.md).
- NewsSearchSkill: searches and ranks recent / historical financial news. See [NewsSearchSkill Design](news-search-skill.md).
- MarketDataSkill: retrieves price movement, volume, fundamentals, and event dates. See [MarketDataSkill Design](market-data-skill.md).
- KMSRetrievalSkill: queries internal knowledge when enabled. See [KMSRetrievalSkill Design](kms-retrieval-skill.md).
- EvidenceSynthesisSkill: clusters evidence into events and builds storyline inputs. See [EvidenceSynthesisSkill Design](evidence-synthesis-skill.md).
- ImpactAnalysisSkill: analyzes likely implications by time horizon. See [ImpactAnalysisSkill Design](impact-analysis-skill.md).
- EvidenceAuditSkill: checks whether each major claim has source support. See [EvidenceAuditSkill Design](evidence-audit-skill.md).
- AnswerCriticSkill: performs self-evaluation and suggests repair actions. See [AnswerCriticSkill Design](answer-critic-skill.md).

## 7. Response Format

Recommended answer structure:

1. Executive Summary
   - Direct answer in 3-5 bullets.
2. What Happened
   - Timeline of key events.
3. Why It Matters
   - Business, market, regulatory, competitive, or macro drivers.
4. Future Impact
   - Near-term, medium-term, and long-term scenarios.
5. Confidence & Caveats
   - What is well-supported, what is uncertain, and what data may be missing.
6. Sources
   - Source IDs, titles, dates, publishers, URLs / KMS URIs.
7. Trace Metadata
   - Query expansion, retrieval window, and evaluator score.

The system should avoid presenting forecasts as certainty. Forward-looking analysis should use scenario language and include uncertainty.

## 8. Self-Evaluation

The evaluator should score the answer before final delivery:

```text
EvaluationResult
- groundedness: 0-5
- citation_coverage: 0-5
- timeline_coherence: 0-5
- contradiction_risk: 0-5
- completeness: 0-5
- user_usefulness: 0-5
- financial_advice_safety: pass | fail
- overall: pass | repair | fail
- repair_instructions
```

Suggested pass criteria:

- Groundedness >= 4.
- Citation coverage >= 4.
- Timeline coherence >= 4.
- Contradiction risk <= 2.
- Financial advice safety must pass.

If the evaluator returns `repair`, the agent should perform one additional retrieval / rewrite loop. If it still fails, return a partial answer with explicit limitations instead of overclaiming.

## 9. Evaluation Harness

Detailed harness plan: [Evaluation Harness Design](evaluation-harness-design.md).

Create a repeatable harness with fixed test questions and expected evaluation rubrics.

### Test Set Categories

- Single-company recent news query.
- Company historical storyline query.
- Industry trend query.
- Cross-company comparison query.
- Ambiguous entity query.
- Query requiring market data.
- Query requiring KMS context.
- Query with conflicting news sources.
- Query where evidence is insufficient.

### Metrics

- Source precision: retrieved sources are relevant.
- Source recall proxy: important known events are included.
- Citation accuracy: citations support the attached claims.
- Timeline accuracy: events are correctly ordered and dated.
- Analysis quality: impact analysis follows from evidence.
- Abstention quality: agent admits uncertainty when evidence is weak.
- Latency and cost per answer.

### Harness Flow

1. Run a fixed query set against the agent.
2. Capture retrieved evidence, final answer, trace metadata, and evaluator result.
3. Score automatically where possible.
4. Send sampled cases to human review for judgment-heavy criteria.
5. Track regressions over time.

## 10. MVP Implementation Plan

Detailed engineering roadmap: [MVP Implementation Roadmap](mvp-implementation-roadmap.md). Phase-by-phase scope and verification gates: [Staged Execution Plan](staged-execution-plan.md).

### Phase 1: Local Skeleton

- Define core data models for evidence, claims, trace metadata, and evaluation result.
- Build an importable core workflow skeleton that can be exercised by tests.
- Add configuration for API keys and enabled sources.
- Implement a mock news adapter so the full workflow can be tested without external dependencies.

### Phase 2: Retrieval & Evidence Store

- Add one real news provider adapter.
- Add one market data adapter.
- Normalize all retrieved items into `EvidenceRecord`.
- Add deduplication by URL, title similarity, and text hash.
- Store retrieval traces in a local SQLite database or JSONL log.

### Phase 3: Agent Workflow

- Implement query planning and entity resolution.
- Implement timeline clustering.
- Generate structured answer with citations.
- Add one repair loop when citations or evidence are insufficient.

### Phase 4: Self-Evaluation

- Implement evaluator prompt / rubric.
- Enforce pass / repair / partial-answer behavior.
- Persist evaluator scores for later analysis.

### Phase 5: Evaluation Harness

- Add benchmark query files.
- Add expected rubrics and golden event lists for a small set of companies / industries.
- Generate an evaluation report with scores, failures, and regression notes.

## 11. Open Questions

- Which licensed financial news providers are available?
- Should the system support only US-listed companies at first?
- What KMS system needs to be integrated?
- Which user-facing interface should wrap the core workflow later?
- What latency target is acceptable for deep research answers?
- Should reports include investment recommendation language, or strictly stop at analysis and scenarios?

## 12. Initial Recommendation

Start with a core workflow MVP using mock adapters first, then one news provider, one market data provider, local evidence persistence, and strict source-backed response formatting. Keep KMS as an adapter interface in the first version, then connect the real KMS once its API and permissions are known.

The first milestone should prove that the system can answer a recent company-news question with a cited timeline, trace metadata, and self-evaluation output. After that, expand to industry-level analysis and benchmark-driven evaluation.
