# EvidenceAuditSkill Design

Status: draft

Related docs:

- [Financial News Agent: Rough Plan](../../plans/financial-news-agent-plan.md)
- [EvidenceSynthesisSkill Design](evidence-synthesis-skill.md)
- [ImpactAnalysisSkill Design](impact-analysis-skill.md)

Reviewed on: 2026-05-20

## 1. Purpose

`EvidenceAuditSkill` checks whether draft answer claims are traceably supported by evidence.

It answers:

- Does each important factual claim cite evidence that actually supports it?
- Are inferences and forward-looking statements labeled correctly?
- Are there unsupported, stale, contradictory, or overconfident claims?
- What repair actions should the graph take before final evaluation?

This skill covers the citation-audit role in the architecture. It should not retrieve sources or rewrite the whole answer by itself.

## 2. Skill vs Node Boundary

`EvidenceAuditSkill` is a reusable skill. It does not know LangGraph state.

`evidence_audit_node` reads the draft answer, answer claims, citations, and evidence records, calls the skill, writes audit findings, and emits LangSmith trace metadata.

```text
evidence_audit_node
- reads: draft_answer, answer_claims, citations, evidence_records, impact_assessment
- calls: EvidenceAuditSkill.audit(...)
- writes: evidence_audit_result, citation_fixes, repair_recommendations
- routes: usually to answer_evaluation_node or repair edge

EvidenceAuditSkill
- input: EvidenceAuditRequest
- output: EvidenceAuditResult
- dependencies: LLMClient, optional citation parser
- no direct dependency on LangGraph state
```

## 3. Responsibilities

### In Scope

- Parse or validate answer claims.
- Check claim-to-evidence support.
- Check citation presence, specificity, and source type.
- Detect claims that cite irrelevant evidence.
- Detect factual claims presented without citations.
- Detect forecasts or opinions presented as facts.
- Suggest targeted repair actions.

### Out of Scope

- New evidence retrieval.
- Full answer generation.
- Final product-level quality scoring.
- Access-control decisions.
- Deciding graph routing without node logic.

## 4. Inputs

### `EvidenceAuditRequest`

```text
EvidenceAuditRequest
- run_id: str
- draft_answer: DraftAnswer
- answer_claims: list[AnswerClaim]
- citations: list[SourceCitation]
- evidence_records: list[EvidenceRecord]
- timeline_events: list[TimelineEvent]
- impact_assessments: list[ImpactAssessment]
- audit_policy: EvidenceAuditPolicy
- as_of_date: date
```

### Input Field Notes

- `answer_claims`: should come from answer generation; if missing, the skill may extract claims before auditing.
- `citations`: maps answer spans or claim IDs to source IDs.
- `audit_policy`: controls required citation coverage by claim type and section.

## 5. Outputs

### `EvidenceAuditResult`

```text
EvidenceAuditResult
- claim_audits: list[ClaimAudit]
- citation_audits: list[SourceCitationAudit]
- unsupported_claims: list[UnsupportedClaim]
- contradiction_findings: list[AuditContradictionFinding]
- repair_recommendations: list[AuditRepairRecommendation]
- summary: EvidenceAuditSummary
- trace: EvidenceAuditTrace
```

### `ClaimAudit`

```text
ClaimAudit
- claim_id: str
- claim_text: str
- claim_type: fact | inference | forecast | caveat | opinion
- support_status: supported | partially_supported | unsupported | contradicted | not_auditable
- cited_evidence_ids: list[str]
- missing_evidence_reason: str | null
- confidence: float
- recommended_action: keep | add_citation | weaken_language | remove | retrieve_more | relabel
```

## 6. Audit Algorithm

Run a claim-first audit pass:

1. Ensure claim inventory exists.
   - Use provided `answer_claims`; extract claims if absent.
2. Map citations.
   - Resolve inline citations, source table IDs, and claim-level evidence IDs.
3. Check support.
   - Compare each claim against cited evidence excerpts and normalized claims.
4. Check claim labeling.
   - Ensure facts, inferences, forecasts, and caveats are not mixed.
5. Check citation coverage.
   - Enforce policy by answer section and claim type.
6. Detect contradictions.
   - Compare draft claims with contradiction flags and conflicting evidence.
7. Recommend repair.
   - Provide targeted actions rather than vague criticism.

## 7. Audit Standards

Use these standards:

- A citation supports a claim only if the cited evidence directly states or clearly supports the claim.
- Market movement claims require market data evidence or a clearly cited market-data source.
- Future impact claims require supporting events plus scenario language.
- A source opinion should be labeled as a source opinion unless independently corroborated.
- KMS evidence must be labeled as internal evidence when used.
- Missing evidence should lead to language weakening, removal, or retrieval repair.

## 8. Validation Rules

Hard validation:

- Every cited evidence ID must exist.
- Every `ClaimAudit.support_status` must be one of the allowed values.
- Every unsupported or contradicted claim must include a recommended action.
- Audit summary counts must equal detailed finding counts.

Soft validation:

- Warn when citation density is too low in `What Happened`.
- Warn when future-impact section has no caveats.
- Warn when the same source supports too many unrelated claims.
- Warn when answer cites low-quality sources for high-importance claims.

## 9. Traceability

`EvidenceAuditSkill` should emit `EvidenceAuditTrace`:

```text
EvidenceAuditTrace
- skill_name
- skill_version
- request_hash
- result_hash
- prompt_id
- prompt_version
- claim_count
- supported_count
- unsupported_count
- contradicted_count
- citation_count
- validation_warnings
```

LangSmith trace should include:

- Node name: `evidence_audit_node`.
- Skill name: `EvidenceAuditSkill`.
- Claim support distribution.
- Unsupported and contradicted claims.
- Repair recommendations.

## 10. Examples

### Example 1: Unsupported Market Move

Draft claim:

```text
The stock fell because investors rejected the new guidance.
```

Expected audit:

- If evidence only shows the stock fell and guidance was issued, mark as partially supported.
- Recommend weakening to "the decline coincided with guidance concerns reported by..." or retrieve more evidence.

### Example 2: Forecast as Fact

Draft claim:

```text
The regulation will reduce bank lending next year.
```

Expected audit:

- Mark as forecast or inference.
- Require scenario language and evidence IDs.
- Recommend weakening if no primary-source or analyst evidence supports it.

## 11. Testing Plan

Unit tests:

- Missing cited evidence ID fails validation.
- Unsupported claim receives repair action.
- Forecast presented as fact is relabeled.
- Market movement claim without market data is flagged.
- KMS evidence citation preserves internal source label.

Benchmark metrics:

- Citation support accuracy.
- Unsupported-claim recall.
- False positive audit rate.
- Repair recommendation usefulness.
- Claim-type classification accuracy.

## 12. Implementation Notes

Suggested module layout:

```text
src/financial_news_agent/skills/evidence_audit.py
src/financial_news_agent/models/audit.py
src/financial_news_agent/prompts/evidence_audit.v1.md
tests/unit/skills/test_evidence_audit.py
```

Suggested public interface:

```text
class EvidenceAuditSkill:
    async def audit(self, request: EvidenceAuditRequest) -> EvidenceAuditResult:
        ...
```
