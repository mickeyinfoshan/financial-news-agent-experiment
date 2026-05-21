# EvidenceSynthesisSkill Design

Status: draft

Related docs:

- [Financial News Agent: Rough Plan](../../plans/financial-news-agent-plan.md)
- [NewsSearchSkill Design](news-search-skill.md)
- [MarketDataSkill Design](market-data-skill.md)
- [KMSRetrievalSkill Design](kms-retrieval-skill.md)

Reviewed on: 2026-05-20

## 1. Purpose

`EvidenceSynthesisSkill` turns normalized evidence records into a structured event timeline and storyline ingredients.

It answers:

- What actually happened, in date order?
- Which evidence records describe the same event?
- Which claims are factual, inferred, conflicting, or weakly supported?
- Which drivers and counter-signals should the answer generator consider?

It should not produce the final user-facing answer, forecast impact by itself, or decide whether the final answer passes evaluation.

## 2. Skill vs Node Boundary

`EvidenceSynthesisSkill` is a reusable skill. It does not know LangGraph state.

`evidence_synthesis_node` reads normalized evidence from graph state, calls the skill, writes timeline events and synthesis notes, and emits LangSmith trace metadata.

```text
evidence_synthesis_node
- reads: research_plan, resolved_entities, evidence_records
- calls: EvidenceSynthesisSkill.synthesize(...)
- writes: timeline_events, normalized_claims, synthesis_notes, contradiction_flags
- routes: usually to impact_analysis_node or answer_generation_node

EvidenceSynthesisSkill
- input: EvidenceSynthesisRequest
- output: EvidenceSynthesisResult
- dependencies: LLMClient, optional clustering utilities, clock
- no direct dependency on LangGraph state
```

## 3. Responsibilities

### In Scope

- Extract and normalize factual claims from evidence records.
- Cluster evidence records into events.
- Build a chronological timeline.
- Identify recurring drivers, themes, and counter-signals.
- Detect source conflicts and unsupported claims.
- Preserve evidence IDs for every event and claim.
- Produce structured inputs for answer generation and impact analysis.

### Out of Scope

- Fetching new evidence.
- Final answer prose.
- Market data API calls.
- User-facing citations.
- Final quality scoring.

## 4. Inputs

### `EvidenceSynthesisRequest`

```text
EvidenceSynthesisRequest
- run_id: str
- research_plan: ResearchPlan
- resolved_entities: list[ResolvedEntity]
- evidence_records: list[EvidenceRecord]
- market_data_snapshots: list[MarketDataSnapshot]
- synthesis_policy: SynthesisPolicy
- as_of_date: date
```

### Input Field Notes

- `evidence_records`: already normalized from news, filings, KMS, transcripts, or API snapshots.
- `market_data_snapshots`: can be treated as structured evidence for timeline and driver context.
- `synthesis_policy`: controls clustering strictness, minimum support, and conflict labeling.

## 5. Outputs

### `EvidenceSynthesisResult`

```text
EvidenceSynthesisResult
- normalized_claims: list[NormalizedClaim]
- timeline_events: list[TimelineEvent]
- storyline_factors: list[StorylineFactor]
- contradiction_flags: list[ContradictionFlag]
- evidence_gaps: list[EvidenceGap]
- trace: EvidenceSynthesisTrace
```

### `TimelineEvent`

```text
TimelineEvent
- event_id: str
- event_date: date | null
- event_time_precision: exact | day | week | month | unknown
- title: str
- summary: str
- event_type: earnings | guidance | product | regulation | macro | market_move | litigation | mna | analyst | other
- entity_ids: list[str]
- supporting_evidence_ids: list[str]
- conflicting_evidence_ids: list[str]
- source_count: int
- confidence: float
- importance_score: float
```

### `NormalizedClaim`

```text
NormalizedClaim
- claim_id: str
- claim_text: str
- claim_type: fact | inference | market_data | source_opinion | caveat
- entity_ids: list[str]
- event_id: str | null
- evidence_ids: list[str]
- confidence: float
- extraction_method: rule | llm | hybrid
```

## 6. Synthesis Algorithm

Run an evidence-first synthesis pass:

1. Validate evidence records.
   - Require source IDs, source type, date metadata when available, and trace hashes.
2. Extract claims.
   - Use structured extraction for article facts, market data facts, KMS notes, and primary-source statements.
3. Cluster claims and records.
   - Group by entity, event date, topic, and semantic similarity.
4. Build timeline events.
   - Create one event per coherent dated development.
5. Score importance.
   - Consider source count, source quality, recency, market movement, and research-plan relevance.
6. Identify contradictions.
   - Label factual disagreement, different interpretation, or stale-vs-current information.
7. Return gaps.
   - Report missing primary sources, thin coverage, no market data, or unclear dates.

## 7. Conflict Handling

Do not collapse disagreement into a single unsupported conclusion.

Conflict labels:

```text
ContradictionFlag
- flag_id: str
- entity_ids: list[str]
- event_ids: list[str]
- evidence_ids: list[str]
- conflict_type: factual | interpretation | stale_data | source_quality | timing
- description: str
- severity: low | medium | high
- recommended_handling: mention_in_answer | retrieve_more | ignore_low_quality | clarify_uncertainty
```

High-severity conflicts should be passed to `AnswerCriticSkill` and may trigger repair retrieval.

## 8. Validation Rules

Hard validation:

- Every timeline event must cite at least one evidence ID.
- Every normalized claim must cite at least one evidence ID.
- `confidence` and `importance_score` must be between 0 and 1.
- Timeline event dates cannot be after `as_of_date` unless explicitly labeled as scheduled future events.

Soft validation:

- Warn when a major event has only one source.
- Warn when market move analysis lacks market data.
- Warn when timeline order depends on incomplete dates.
- Warn when KMS evidence is used without public corroboration for public-company claims.

## 9. Traceability

`EvidenceSynthesisSkill` should emit `EvidenceSynthesisTrace`:

```text
EvidenceSynthesisTrace
- skill_name
- skill_version
- request_hash
- result_hash
- evidence_count_by_type
- claim_count
- timeline_event_count
- contradiction_count
- gap_count
- prompt_ids
- validation_warnings
```

LangSmith trace should include:

- Node name: `evidence_synthesis_node`.
- Skill name: `EvidenceSynthesisSkill`.
- Evidence counts by type.
- Timeline event count.
- Contradiction flags and evidence gaps.

## 10. Examples

### Example 1: Earnings Storyline

Expected behavior:

- Cluster earnings report, guidance commentary, analyst reactions, and stock move into separate but related events.
- Preserve market data snapshots as supporting evidence for price movement.
- Flag if guidance is reported differently by different publishers.

### Example 2: Industry Pressure

Expected behavior:

- Group rates, policy, demand, commodity costs, and company-specific examples into storyline factors.
- Keep counter-signals such as subsidies, order growth, or easing input costs.

## 11. Testing Plan

Unit tests:

- Every output claim has evidence IDs.
- Duplicate articles cluster into one event.
- Conflicting evidence produces a contradiction flag.
- Incomplete dates use lower time precision.
- KMS-only factual claims are flagged for corroboration when policy requires it.

Benchmark metrics:

- Timeline event recall.
- Timeline date correctness.
- Duplicate clustering quality.
- Claim grounding completeness.
- Conflict detection accuracy.

## 12. Implementation Notes

Suggested module layout:

```text
src/financial_news_agent/skills/evidence_synthesis.py
src/financial_news_agent/models/evidence.py
src/financial_news_agent/models/timeline.py
src/financial_news_agent/prompts/evidence_synthesis.v1.md
tests/unit/skills/test_evidence_synthesis.py
```

Suggested public interface:

```text
class EvidenceSynthesisSkill:
    async def synthesize(self, request: EvidenceSynthesisRequest) -> EvidenceSynthesisResult:
        ...
```
